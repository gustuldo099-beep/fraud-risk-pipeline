"""
Schemas Pydantic para request/response da API.
Validação automática + documentação no Swagger gerada a partir daqui.
"""

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class RiskLabel(str, Enum):
    LOW = "BAIXO"
    MEDIUM = "MÉDIO"
    HIGH = "ALTO"


class RiskResponse(BaseModel):
    client_id: str
    client_name: str
    home_city: str
    risk_score: float = Field(..., ge=0, le=100, description="Score de risco 0-100")
    risk_label: RiskLabel
    fraud_flag_count: int = Field(..., ge=0, description="Total de flags de fraude no histórico")
    avg_amount: float = Field(..., description="Ticket médio de transações (R$)")
    total_transactions: int
    calculated_at: datetime

    model_config = {
        "json_schema_extra": {
            "example": {
                "client_id": "a3f1c2d4-...",
                "client_name": "João Silva",
                "home_city": "São Paulo",
                "risk_score": 72.5,
                "risk_label": "ALTO",
                "fraud_flag_count": 3,
                "avg_amount": 1540.0,
                "total_transactions": 47,
                "calculated_at": "2024-06-01T10:00:00",
            }
        }
    }


class FraudSummaryResponse(BaseModel):
    origin_city: str
    total_transactions: int
    high_risk_transactions: int
    fraud_rate_pct: float = Field(..., description="% de transações com score >= 50")
    avg_fraud_score: float
    total_amount: float

    model_config = {
        "json_schema_extra": {
            "example": {
                "origin_city": "Manaus",
                "total_transactions": 312,
                "high_risk_transactions": 45,
                "fraud_rate_pct": 14.42,
                "avg_fraud_score": 38.7,
                "total_amount": 480250.0,
            }
        }
    }


class HealthResponse(BaseModel):
    status: str
    db_connected: bool
    version: str
