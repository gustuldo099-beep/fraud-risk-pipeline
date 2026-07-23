"""
Regras de negócio para detecção de fraude.
Estas funções são testáveis isoladamente (sem banco) — lógica pura Python/Pandas.
"""

import pandas as pd


def flag_high_value_transaction(
    df: pd.DataFrame,
    client_avg_col: str = "avg_amount",
    amount_col: str = "amount",
    multiplier: float = 3.0,
) -> pd.Series:
    """Sinaliza transações com valor N vezes acima da média do cliente."""
    return (df[amount_col] > df[client_avg_col] * multiplier).astype(int)


def flag_unusual_location(
    df: pd.DataFrame,
    usual_city_col: str = "usual_city",
    origin_city_col: str = "origin_city",
) -> pd.Series:
    """Sinaliza transações originadas em cidade diferente do padrão do cliente."""
    return (df[usual_city_col] != df[origin_city_col]).astype(int)


def calculate_fraud_score(df: pd.DataFrame) -> pd.Series:
    """
    Combina os flags de fraude em um score 0-100.
    Lógica simples e auditável — ideal para demonstrar entendimento de negócio.
    """
    score = pd.Series(0, index=df.index, dtype=float)
    if "flag_high_value" in df.columns:
        score += df["flag_high_value"] * 50
    if "flag_unusual_location" in df.columns:
        score += df["flag_unusual_location"] * 30
    # Transações noturnas (00h-05h) somam risco
    if "hour" in df.columns:
        score += ((df["hour"] >= 0) & (df["hour"] < 5)).astype(int) * 20
    return score.clip(0, 100)
