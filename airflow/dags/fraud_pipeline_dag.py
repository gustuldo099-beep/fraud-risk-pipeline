"""
DAG principal do pipeline de fraude e risco de crédito.
Roda diariamente, executando todo o ciclo ELT.
"""

from datetime import datetime, timedelta
from airflow import DAG
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

default_args = {
    "owner": "fraud-team",
    "retries": 2,
    "retry_delay": timedelta(minutes=5),
    "email_on_failure": False,
}

DBT_DIR = "/opt/airflow/dbt"

with DAG(
    dag_id="fraud_risk_pipeline",
    description="Pipeline ELT de detecção de fraude e risco de crédito",
    schedule="@daily",
    start_date=datetime(2024, 1, 1),
    catchup=False,
    default_args=default_args,
    tags=["fraud", "risk", "fintech"],
) as dag:

    # ── Task 1: Gera dados sintéticos ─────────────────────────────────
    extract_data = BashOperator(
        task_id="extract_data",
        bash_command="cd /opt/airflow && python -m src.ingestion.generate_data",
    )

    # ── Task 2: Valida que os arquivos foram gerados ──────────────────
    validate_raw = BashOperator(
        task_id="validate_raw_data",
        bash_command=(
            "test -f /opt/airflow/raw/transactions.parquet && "
            "test -f /opt/airflow/raw/clients.parquet && "
            "echo 'Raw files OK'"
        ),
    )

    # ── Task 3: Carrega no PostgreSQL ─────────────────────────────────
    load_to_postgres = BashOperator(
        task_id="load_to_postgres",
        bash_command="cd /opt/airflow && python -m src.ingestion.load_raw",
    )

    # ── Task 4: Executa modelos dbt ───────────────────────────────────
    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=f"cd {DBT_DIR} && dbt run --profiles-dir .",
    )

    # ── Task 5: Testes de qualidade dbt ──────────────────────────────
    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=f"cd {DBT_DIR} && dbt test --profiles-dir .",
    )

    # ── Dependências ──────────────────────────────────────────────────
    extract_data >> validate_raw >> load_to_postgres >> dbt_run >> dbt_test
