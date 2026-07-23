"""
Cálculo de Score de Risco de Crédito (propensão à inadimplência).
Baseado em métricas de comportamento transacional do cliente.
"""

import pandas as pd


def calculate_risk_score(client_metrics: pd.DataFrame) -> pd.Series:
    """
    Calcula um score de risco 0-100 baseado em:
    - Frequência de transações de alto valor
    - Variância no comportamento de gastos
    - Histórico de flags de fraude
    """
    score = pd.Series(50.0, index=client_metrics.index)  # Baseline neutro

    if "fraud_flag_count" in client_metrics.columns:
        score += client_metrics["fraud_flag_count"].clip(0, 5) * 8

    if "transaction_value_cv" in client_metrics.columns:
        # Coeficiente de variação alto = comportamento errático
        score += (client_metrics["transaction_value_cv"] > 1.5).astype(int) * 10

    if "avg_amount" in client_metrics.columns:
        # Clientes com ticket médio muito alto = maior risco de exposição
        high_ticket = (client_metrics["avg_amount"] > 10_000).astype(int)
        score += high_ticket * 5

    return score.clip(0, 100).round(2)
