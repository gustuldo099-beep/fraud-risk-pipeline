"""
Testes unitários da API usando TestClient do FastAPI.
Não precisa de banco real — mockamos a dependência get_db.
"""

from datetime import datetime
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.engine import MappingResult

from src.api.main import app
from src.api.dependencies import get_db

client = TestClient(app)


def _mock_risk_row():
    return {
        "client_id": "abc-123",
        "client_name": "Maria Souza",
        "home_city": "São Paulo",
        "risk_score": 75.0,
        "fraud_flag_count": 4,
        "avg_amount": 2300.0,
        "total_transactions": 62,
        "calculated_at": datetime(2024, 6, 1, 10, 0, 0),
    }


def _make_mock_db(rows):
    """Cria um mock de sessão SQLAlchemy que retorna `rows` em qualquer execute()."""
    mock_result = MagicMock()
    mock_result.mappings.return_value.first.return_value = rows[0] if rows else None
    mock_result.mappings.return_value.all.return_value = rows

    mock_db = MagicMock()
    mock_db.execute.return_value = mock_result
    return mock_db


@pytest.fixture
def mock_db_client():
    """Substitui get_db pelo mock durante os testes."""
    mock_db = _make_mock_db([_mock_risk_row()])
    app.dependency_overrides[get_db] = lambda: mock_db
    yield client
    app.dependency_overrides.clear()


# ── Testes de /health ─────────────────────────────────────────────────────────

def test_health_check_returns_200():
    with patch("src.api.main.engine") as mock_engine:
        mock_engine.connect.return_value.__enter__ = MagicMock()
        mock_engine.connect.return_value.__exit__ = MagicMock(return_value=False)
        response = client.get("/health")
    assert response.status_code == 200


# ── Testes de /risco/cliente/{id} ─────────────────────────────────────────────

def test_get_risk_score_found(mock_db_client):
    response = mock_db_client.get("/risco/cliente/abc-123")
    assert response.status_code == 200
    data = response.json()
    assert data["client_id"] == "abc-123"
    assert data["risk_score"] == 75.0
    assert data["risk_label"] == "ALTO"


def test_get_risk_score_not_found():
    mock_db = _make_mock_db([])
    mock_db.execute.return_value.mappings.return_value.first.return_value = None
    app.dependency_overrides[get_db] = lambda: mock_db

    response = client.get("/risco/cliente/nao-existe")
    assert response.status_code == 404
    assert "não encontrado" in response.json()["detail"]

    app.dependency_overrides.clear()


def test_risk_label_low():
    mock_db = _make_mock_db([{**_mock_risk_row(), "risk_score": 30.0}])
    app.dependency_overrides[get_db] = lambda: mock_db

    response = client.get("/risco/cliente/abc-123")
    assert response.json()["risk_label"] == "BAIXO"

    app.dependency_overrides.clear()


def test_risk_label_medium():
    mock_db = _make_mock_db([{**_mock_risk_row(), "risk_score": 55.0}])
    app.dependency_overrides[get_db] = lambda: mock_db

    response = client.get("/risco/cliente/abc-123")
    assert response.json()["risk_label"] == "MÉDIO"

    app.dependency_overrides.clear()


# ── Testes de paginação ───────────────────────────────────────────────────────

def test_list_clients_pagination_default(mock_db_client):
    response = mock_db_client.get("/risco/clientes")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_list_clients_pagination_invalid_limit():
    response = client.get("/risco/clientes?limit=0")
    assert response.status_code == 422  # Pydantic valida ge=1


def test_list_clients_pagination_limit_too_high():
    response = client.get("/risco/clientes?limit=999")
    assert response.status_code == 422  # Pydantic valida le=100
