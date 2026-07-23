"""
Dashboard de Fraude e Risco de Crédito
Consome os marts gerados pelo dbt: mart_fraud_analysis e mart_risk_score
"""

import os

import pandas as pd
import streamlit as st
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

from dashboard.components import (
    fraud_rate_by_city_chart,
    fraud_score_distribution_chart,
    high_risk_clients_table,
    kpi_cards,
    risk_score_scatter_chart,
)

load_dotenv()

# ── Configuração da página ────────────────────────────────────────────────────
st.set_page_config(
    page_title="Fraud Risk Dashboard",
    page_icon="🏦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Conexão com o banco ───────────────────────────────────────────────────────
@st.cache_resource
def get_engine():
    url = (
        f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
    )
    return create_engine(url)


@st.cache_data(ttl=300)  # Cache de 5 minutos — evita query a cada interação do filtro
def load_fraud_data() -> pd.DataFrame:
    engine = get_engine()
    return pd.read_sql("SELECT * FROM marts.mart_fraud_analysis", engine)


@st.cache_data(ttl=300)
def load_risk_data() -> pd.DataFrame:
    engine = get_engine()
    return pd.read_sql("SELECT * FROM marts.mart_risk_score", engine)


# ── Sidebar: filtros ──────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🏦 Fraud Risk")
    st.caption("Pipeline de Análise de Fraude e Risco de Crédito")
    st.divider()

    st.subheader("Filtros")
    min_fraud_score = st.slider(
        "Score mínimo de fraude", min_value=0, max_value=100, value=0, step=5
    )
    selected_cities = st.multiselect(
        "Cidades de origem",
        options=[
            "São Paulo", "Rio de Janeiro", "Belo Horizonte", "Curitiba",
            "Porto Alegre", "Salvador", "Recife", "Fortaleza", "Manaus", "Goiânia",
        ],
        default=[],
        placeholder="Todas as cidades",
    )
    st.divider()
    st.caption("Dados atualizados a cada 5 min")


# ── Carregamento dos dados ────────────────────────────────────────────────────
try:
    fraud_df = load_fraud_data()
    risk_df = load_risk_data()
except Exception as e:
    st.error(f"Erro ao conectar com o banco de dados: {e}")
    st.info("Certifique-se de que o PostgreSQL está rodando e o dbt foi executado (`make dbt-run`).")
    st.stop()

# Aplica filtros
if selected_cities:
    fraud_df = fraud_df[fraud_df["origin_city"].isin(selected_cities)]

fraud_df_filtered = fraud_df[fraud_df["avg_fraud_score"] >= min_fraud_score]


# ── Header ────────────────────────────────────────────────────────────────────
st.title("🏦 Fraud Risk Dashboard")
st.caption("Análise de detecção de fraude e risco de crédito em transações bancárias")
st.divider()


# ── KPI Cards ─────────────────────────────────────────────────────────────────
total_tx = int(fraud_df_filtered["total_transactions"].sum())
high_risk_tx = int(fraud_df_filtered["high_risk_transactions"].sum())
avg_score = float(fraud_df_filtered["avg_fraud_score"].mean()) if len(fraud_df_filtered) else 0.0
total_volume = float(fraud_df_filtered["total_amount"].sum())

cards = kpi_cards(total_tx, high_risk_tx, avg_score, total_volume)
cols = st.columns(4)
for col, card in zip(cols, cards):
    with col:
        st.metric(
            label=card["label"],
            value=card["value"],
            delta=card["delta"],
        )

st.divider()


# ── Linha 1: Fraude por cidade + distribuição de scores ───────────────────────
col1, col2 = st.columns([1.2, 1])

with col1:
    st.plotly_chart(
        fraud_rate_by_city_chart(fraud_df_filtered),
        use_container_width=True,
    )

with col2:
    st.plotly_chart(
        fraud_score_distribution_chart(fraud_df_filtered),
        use_container_width=True,
    )


# ── Linha 2: Scatter risco vs ticket médio ────────────────────────────────────
st.plotly_chart(
    risk_score_scatter_chart(risk_df),
    use_container_width=True,
)


# ── Linha 3: Tabela de clientes alto risco ────────────────────────────────────
st.subheader("🚨 Clientes com Maior Score de Risco")
table_df = high_risk_clients_table(risk_df)
st.dataframe(
    table_df,
    use_container_width=True,
    hide_index=True,
    column_config={
        "Score Risco": st.column_config.ProgressColumn(
            "Score Risco",
            min_value=0,
            max_value=100,
            format="%.1f",
        ),
        "Ticket Médio (R$)": st.column_config.NumberColumn(
            "Ticket Médio (R$)",
            format="R$ %.2f",
        ),
    },
)
