"""
Testes de integração — validam o pipeline de ponta a ponta.

Requerem banco PostgreSQL real rodando (usado no CI via GitHub Actions service).
Rodam com: pytest tests/integration/ -v

Variáveis de ambiente necessárias (lidas do .env ou do CI):
  POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB, POSTGRES_USER, POSTGRES_PASSWORD
"""

import os
from pathlib import Path

import pandas as pd
import pytest
from sqlalchemy import create_engine, inspect, text


# ── Fixture: engine compartilhado entre todos os testes ──────────────────────

@pytest.fixture(scope="module")
def db_engine():
    url = (
        f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@{os.getenv('POSTGRES_HOST', 'localhost')}:{os.getenv('POSTGRES_PORT', '5432')}"
        f"/{os.getenv('POSTGRES_DB', 'fraud_db_test')}"
    )
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture(scope="module")
def seeded_db(db_engine):
    """
    Garante que o banco tem dados antes dos testes de integração.
    Roda generate_data + load_raw uma única vez para o módulo inteiro.
    """
    from src.ingestion.generate_data import generate_clients, generate_transactions, save_raw
    from src.ingestion.load_raw import load_parquet_to_postgres

    # Gera volume menor para o CI ser rápido
    clients = generate_clients(n=50)
    transactions = generate_transactions(clients, n=500, fraud_rate=0.05)
    save_raw(clients, transactions)

    raw_path = Path("raw")
    with db_engine.connect() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS raw"))
        conn.commit()

    load_parquet_to_postgres(raw_path / "clients.parquet", "clients", db_engine)
    load_parquet_to_postgres(raw_path / "transactions.parquet", "transactions", db_engine)

    return db_engine


# ── Testes de ingestão (camada raw) ──────────────────────────────────────────

class TestIngestion:
    def test_raw_clients_table_exists(self, seeded_db):
        inspector = inspect(seeded_db)
        assert "clients" in inspector.get_table_names(schema="raw")

    def test_raw_transactions_table_exists(self, seeded_db):
        inspector = inspect(seeded_db)
        assert "transactions" in inspector.get_table_names(schema="raw")

    def test_raw_clients_row_count(self, seeded_db):
        with seeded_db.connect() as conn:
            count = conn.execute(text("SELECT COUNT(*) FROM raw.clients")).scalar()
        assert count == 50

    def test_raw_transactions_row_count(self, seeded_db):
        with seeded_db.connect() as conn:
            count = conn.execute(text("SELECT COUNT(*) FROM raw.transactions")).scalar()
        assert count == 500

    def test_raw_transactions_no_negative_amounts(self, seeded_db):
        with seeded_db.connect() as conn:
            neg = conn.execute(
                text("SELECT COUNT(*) FROM raw.transactions WHERE amount <= 0")
            ).scalar()
        assert neg == 0

    def test_raw_transactions_no_null_ids(self, seeded_db):
        with seeded_db.connect() as conn:
            nulls = conn.execute(
                text("SELECT COUNT(*) FROM raw.transactions WHERE transaction_id IS NULL")
            ).scalar()
        assert nulls == 0

    def test_raw_fraud_rate_is_reasonable(self, seeded_db):
        """Taxa de fraude injetada deve estar entre 3% e 8% (pedimos 5%)."""
        with seeded_db.connect() as conn:
            total = conn.execute(text("SELECT COUNT(*) FROM raw.transactions")).scalar()
            fraud = conn.execute(
                text("SELECT COUNT(*) FROM raw.transactions WHERE is_fraud_injected = true")
            ).scalar()
        rate = fraud / total
        assert 0.03 <= rate <= 0.08, f"Taxa de fraude fora do esperado: {rate:.2%}"


# ── Testes de geração de dados (sem banco) ────────────────────────────────────

class TestDataGeneration:
    def test_parquet_files_exist_after_seed(self):
        assert Path("raw/clients.parquet").exists()
        assert Path("raw/transactions.parquet").exists()

    def test_parquet_schema_clients(self):
        df = pd.read_parquet("raw/clients.parquet")
        required = {"client_id", "cpf", "name", "city", "avg_transaction_value", "bank_code"}
        assert required.issubset(set(df.columns)), f"Colunas faltando: {required - set(df.columns)}"

    def test_parquet_schema_transactions(self):
        df = pd.read_parquet("raw/transactions.parquet")
        required = {"transaction_id", "client_id", "amount", "transaction_type", "origin_city", "timestamp"}
        assert required.issubset(set(df.columns))

    def test_all_clients_have_transactions(self):
        clients = pd.read_parquet("raw/clients.parquet")
        transactions = pd.read_parquet("raw/transactions.parquet")
        clients_with_tx = set(transactions["client_id"].unique())
        all_clients = set(clients["client_id"].unique())
        # Com 50 clientes e 500 transações, pelo menos 80% deve ter ao menos 1 transação
        coverage = len(clients_with_tx & all_clients) / len(all_clients)
        assert coverage >= 0.8, f"Cobertura de clientes com transações: {coverage:.0%}"


# ── Testes da API com banco real ──────────────────────────────────────────────

class TestAPIIntegration:
    """
    Testa os endpoints com banco real — complementa os testes unitários com mock.
    Requer que o dbt tenha sido executado antes (marts precisam existir).
    """

    @pytest.fixture(autouse=True)
    def override_db(self, seeded_db):
        """Substitui a engine da API pela engine de teste."""
        import src.api.dependencies as deps
        original = deps.engine
        deps.engine = seeded_db
        # Recria a SessionLocal apontando para o banco de teste
        from sqlalchemy.orm import sessionmaker
        deps.SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=seeded_db)
        yield
        deps.engine = original

    def test_health_endpoint_with_real_db(self):
        from fastapi.testclient import TestClient
        from src.api.main import app
        response = TestClient(app).get("/health")
        assert response.status_code == 200
        assert response.json()["db_connected"] is True

    def test_fraud_summary_returns_list(self, seeded_db):
        """Verifica que o endpoint de fraude retorna lista — dbt precisa ter rodado."""
        inspector = inspect(seeded_db)
        marts_exist = "mart_fraud_analysis" in inspector.get_table_names(schema="marts")
        if not marts_exist:
            pytest.skip("Marts não encontrados — rode `make dbt-run` antes dos testes de integração")

        from fastapi.testclient import TestClient
        from src.api.main import app
        response = TestClient(app).get("/fraude/resumo")
        assert response.status_code == 200
        assert isinstance(response.json(), list)
