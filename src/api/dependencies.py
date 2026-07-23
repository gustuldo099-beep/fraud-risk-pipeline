"""
Dependências injetáveis da API (conexão com banco, paginação).
Usar Depends() do FastAPI mantém os endpoints limpos e testáveis.
"""

import os
from typing import Annotated

from dotenv import load_dotenv
from fastapi import Depends, Query
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session, sessionmaker

load_dotenv()


def _build_db_url() -> str:
    return (
        f"postgresql+psycopg2://{os.getenv('POSTGRES_USER')}:{os.getenv('POSTGRES_PASSWORD')}"
        f"@{os.getenv('POSTGRES_HOST')}:{os.getenv('POSTGRES_PORT')}/{os.getenv('POSTGRES_DB')}"
    )


engine = create_engine(_build_db_url(), pool_pre_ping=True)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db():
    """Injeta uma sessão de banco e garante fechamento após cada request."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_pagination(
    limit: Annotated[int, Query(ge=1, le=100, description="Máximo de registros")] = 20,
    offset: Annotated[int, Query(ge=0, description="Offset para paginação")] = 0,
) -> dict:
    return {"limit": limit, "offset": offset}


# Tipos reutilizáveis nos endpoints
DBSession = Annotated[Session, Depends(get_db)]
Pagination = Annotated[dict, Depends(get_pagination)]
