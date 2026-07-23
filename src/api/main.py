"""
API FastAPI — expõe scores de risco e análise de fraude.
Documentação automática disponível em /docs (Swagger) e /redoc.
"""

from datetime import datetime

from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from .dependencies import DBSession, Pagination, engine
from .schemas import FraudSummaryResponse, HealthResponse, RiskLabel, RiskResponse

app = FastAPI(
    title="Fraud & Risk API",
    description=(
        "API de consulta de score de risco de crédito e análise de fraude "
        "em transações bancárias. Alimentada pelo pipeline dbt."
    ),
    version="0.1.0",
    contact={"name": "Gustavo Henrique Barbosa", "url": "https://github.com/gustuldo099-beep"},
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _risk_label(score: float) -> RiskLabel:
    if score < 40:
        return RiskLabel.LOW
    if score < 70:
        return RiskLabel.MEDIUM
    return RiskLabel.HIGH


# ── Endpoints ─────────────────────────────────────────────────────────────────

@app.get("/health", response_model=HealthResponse, tags=["Infraestrutura"])
def health_check():
    """Verifica se a API e o banco estão respondendo."""
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db_ok = True
    except Exception:
        db_ok = False
    return HealthResponse(status="ok" if db_ok else "degraded", db_connected=db_ok, version="0.1.0")


@app.get(
    "/risco/cliente/{client_id}",
    response_model=RiskResponse,
    tags=["Risco de Crédito"],
    summary="Score de risco de um cliente",
)
def get_risk_score(client_id: str, db: DBSession):
    """
    Retorna o score de risco de crédito de um cliente pelo seu ID.

    O score é calculado pelo dbt no mart `mart_risk_score` com base em:
    - Histórico de flags de fraude
    - Volatilidade de gastos (coeficiente de variação)
    - Ticket médio das transações
    """
    row = db.execute(
        text("""
            SELECT
                client_id,
                client_name,
                home_city,
                risk_score,
                fraud_flag_count,
                avg_amount,
                total_transactions,
                calculated_at
            FROM marts.mart_risk_score
            WHERE client_id = :client_id
        """),
        {"client_id": client_id},
    ).mappings().first()

    if not row:
        raise HTTPException(
            status_code=404,
            detail=f"Cliente '{client_id}' não encontrado. Verifique se o dbt foi executado.",
        )

    return RiskResponse(
        client_id=row["client_id"],
        client_name=row["client_name"],
        home_city=row["home_city"],
        risk_score=float(row["risk_score"]),
        risk_label=_risk_label(float(row["risk_score"])),
        fraud_flag_count=int(row["fraud_flag_count"]),
        avg_amount=float(row["avg_amount"]),
        total_transactions=int(row["total_transactions"]),
        calculated_at=row["calculated_at"] or datetime.now(),
    )


@app.get(
    "/risco/clientes",
    response_model=list[RiskResponse],
    tags=["Risco de Crédito"],
    summary="Lista clientes ordenados por risco",
)
def list_clients_by_risk(db: DBSession, pagination: Pagination):
    """
    Retorna clientes ordenados por score de risco (maior primeiro).
    Suporta paginação via `limit` e `offset`.
    """
    rows = db.execute(
        text("""
            SELECT
                client_id, client_name, home_city, risk_score,
                fraud_flag_count, avg_amount, total_transactions, calculated_at
            FROM marts.mart_risk_score
            ORDER BY risk_score DESC
            LIMIT :limit OFFSET :offset
        """),
        pagination,
    ).mappings().all()

    return [
        RiskResponse(
            client_id=r["client_id"],
            client_name=r["client_name"],
            home_city=r["home_city"],
            risk_score=float(r["risk_score"]),
            risk_label=_risk_label(float(r["risk_score"])),
            fraud_flag_count=int(r["fraud_flag_count"]),
            avg_amount=float(r["avg_amount"]),
            total_transactions=int(r["total_transactions"]),
            calculated_at=r["calculated_at"] or datetime.now(),
        )
        for r in rows
    ]


@app.get(
    "/fraude/resumo",
    response_model=list[FraudSummaryResponse],
    tags=["Análise de Fraude"],
    summary="Resumo de fraude por cidade de origem",
)
def get_fraud_summary(db: DBSession, pagination: Pagination):
    """
    Retorna cidades ordenadas por taxa de fraude (maior primeiro).
    Agrega transações do mart `mart_fraud_analysis`.
    """
    rows = db.execute(
        text("""
            SELECT
                origin_city,
                SUM(total_transactions)      AS total_transactions,
                SUM(high_risk_transactions)  AS high_risk_transactions,
                ROUND(
                    SUM(high_risk_transactions)::numeric
                    / NULLIF(SUM(total_transactions), 0) * 100, 2
                )                            AS fraud_rate_pct,
                ROUND(AVG(avg_fraud_score)::numeric, 2) AS avg_fraud_score,
                SUM(total_amount)            AS total_amount
            FROM marts.mart_fraud_analysis
            GROUP BY origin_city
            ORDER BY fraud_rate_pct DESC NULLS LAST
            LIMIT :limit OFFSET :offset
        """),
        pagination,
    ).mappings().all()

    return [
        FraudSummaryResponse(
            origin_city=r["origin_city"],
            total_transactions=int(r["total_transactions"]),
            high_risk_transactions=int(r["high_risk_transactions"]),
            fraud_rate_pct=float(r["fraud_rate_pct"] or 0),
            avg_fraud_score=float(r["avg_fraud_score"] or 0),
            total_amount=float(r["total_amount"]),
        )
        for r in rows
    ]


@app.get(
    "/fraude/clientes-alto-risco",
    response_model=list[RiskResponse],
    tags=["Análise de Fraude"],
    summary="Clientes com score de fraude acima do limiar",
)
def get_high_risk_clients(db: DBSession, pagination: Pagination, min_score: float = 70.0):
    """
    Retorna clientes cujo score de risco supera `min_score` (padrão: 70).
    Útil para priorizar análises manuais de compliance.
    """
    rows = db.execute(
        text("""
            SELECT
                client_id, client_name, home_city, risk_score,
                fraud_flag_count, avg_amount, total_transactions, calculated_at
            FROM marts.mart_risk_score
            WHERE risk_score >= :min_score
            ORDER BY risk_score DESC
            LIMIT :limit OFFSET :offset
        """),
        {"min_score": min_score, **pagination},
    ).mappings().all()

    return [
        RiskResponse(
            client_id=r["client_id"],
            client_name=r["client_name"],
            home_city=r["home_city"],
            risk_score=float(r["risk_score"]),
            risk_label=_risk_label(float(r["risk_score"])),
            fraud_flag_count=int(r["fraud_flag_count"]),
            avg_amount=float(r["avg_amount"]),
            total_transactions=int(r["total_transactions"]),
            calculated_at=r["calculated_at"] or datetime.now(),
        )
        for r in rows
    ]
