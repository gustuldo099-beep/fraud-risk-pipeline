"""
Componentes reutilizáveis do dashboard Streamlit.
Separar de app.py mantém o código organizado e testável.
"""

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def kpi_cards(total_tx: int, high_risk_tx: int, avg_fraud_score: float, total_volume: float):
    """Retorna os dados dos 4 KPI cards do topo."""
    return [
        {
            "label": "Total de Transações",
            "value": f"{total_tx:,}".replace(",", "."),
            "delta": None,
        },
        {
            "label": "Transações Alto Risco",
            "value": f"{high_risk_tx:,}".replace(",", "."),
            "delta": f"{(high_risk_tx / total_tx * 100):.1f}% do total" if total_tx else "0%",
        },
        {
            "label": "Score Médio de Fraude",
            "value": f"{avg_fraud_score:.1f}",
            "delta": "0-100",
        },
        {
            "label": "Volume Total (R$)",
            "value": f"R$ {total_volume:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."),
            "delta": None,
        },
    ]


def fraud_rate_by_city_chart(df: pd.DataFrame) -> go.Figure:
    """Gráfico de barras horizontais: taxa de fraude por cidade de origem."""
    city_stats = (
        df.groupby("origin_city")
        .agg(
            total=("total_transactions", "sum"),
            high_risk=("high_risk_transactions", "sum"),
        )
        .assign(fraud_rate=lambda x: (x["high_risk"] / x["total"] * 100).round(2))
        .sort_values("fraud_rate", ascending=True)
        .tail(10)
        .reset_index()
    )

    fig = px.bar(
        city_stats,
        x="fraud_rate",
        y="origin_city",
        orientation="h",
        labels={"fraud_rate": "Taxa de Fraude (%)", "origin_city": "Cidade"},
        title="Top 10 Cidades por Taxa de Fraude",
        color="fraud_rate",
        color_continuous_scale="Reds",
    )
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        coloraxis_showscale=False,
        margin=dict(l=0, r=0, t=40, b=0),
    )
    return fig


def fraud_score_distribution_chart(df: pd.DataFrame) -> go.Figure:
    """Histograma de distribuição dos scores de fraude."""
    fig = px.histogram(
        df,
        x="avg_fraud_score",
        nbins=20,
        labels={"avg_fraud_score": "Score de Fraude", "count": "Qtd Clientes"},
        title="Distribuição do Score de Fraude por Cliente",
        color_discrete_sequence=["#E63946"],
    )
    fig.add_vline(
        x=50, line_dash="dash", line_color="orange",
        annotation_text="Limiar de risco (50)", annotation_position="top right",
    )
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=40, b=0),
    )
    return fig


def risk_score_scatter_chart(df: pd.DataFrame) -> go.Figure:
    """Scatter: ticket médio vs score de risco — identifica clientes de alta exposição."""
    df = df.copy()
    df["risk_label"] = pd.cut(
        df["risk_score"],
        bins=[0, 40, 70, 100],
        labels=["Baixo", "Médio", "Alto"],
    )
    fig = px.scatter(
        df,
        x="avg_amount",
        y="risk_score",
        color="risk_label",
        color_discrete_map={"Baixo": "#2DC653", "Médio": "#F4A261", "Alto": "#E63946"},
        hover_data=["client_id", "total_transactions"],
        labels={"avg_amount": "Ticket Médio (R$)", "risk_score": "Score de Risco"},
        title="Ticket Médio vs Score de Risco por Cliente",
        opacity=0.6,
    )
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=0, r=0, t=40, b=0),
    )
    return fig


def high_risk_clients_table(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna os 20 clientes com maior score de risco para exibição em tabela."""
    return (
        df[["client_id", "client_name", "home_city", "risk_score", "fraud_flag_count", "avg_amount"]]
        .sort_values("risk_score", ascending=False)
        .head(20)
        .rename(columns={
            "client_id": "ID",
            "client_name": "Nome",
            "home_city": "Cidade",
            "risk_score": "Score Risco",
            "fraud_flag_count": "Flags Fraude",
            "avg_amount": "Ticket Médio (R$)",
        })
        .reset_index(drop=True)
    )
