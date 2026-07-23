"""
Carrega os arquivos Parquet da pasta /raw para o PostgreSQL (camada staging).
Usa SQLAlchemy para conexão e upsert eficiente.
"""

import os
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()


def get_engine():
    url = (
        f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
    )
    return create_engine(url)


def load_parquet_to_postgres(parquet_path: Path, table_name: str, engine) -> None:
    df = pd.read_parquet(parquet_path)
    df.to_sql(table_name, engine, schema="raw", if_exists="replace", index=False)
    print(f"[load_raw] {len(df)} registros carregados em raw.{table_name}")


if __name__ == "__main__":
    engine = get_engine()
    raw_path = Path("raw")

    with engine.connect() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS raw"))
        conn.commit()

    load_parquet_to_postgres(raw_path / "clients.parquet", "clients", engine)
    load_parquet_to_postgres(raw_path / "transactions.parquet", "transactions", engine)
