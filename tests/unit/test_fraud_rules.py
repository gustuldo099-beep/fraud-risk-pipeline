"""Testes unitários para as regras de detecção de fraude."""

import pandas as pd
import pytest
from src.transformations.fraud_rules import (
    flag_high_value_transaction,
    flag_unusual_location,
    calculate_fraud_score,
)


@pytest.fixture
def sample_transactions():
    return pd.DataFrame({
        "amount":       [100.0, 1500.0, 200.0, 5000.0],
        "avg_amount":   [300.0, 300.0,  300.0, 300.0],
        "origin_city":  ["São Paulo", "Rio de Janeiro", "São Paulo", "Manaus"],
        "usual_city":   ["São Paulo", "São Paulo",      "São Paulo", "São Paulo"],
        "hour":         [10,    14,    2,     22],
    })


def test_flag_high_value_normal_transaction(sample_transactions):
    result = flag_high_value_transaction(
        sample_transactions, client_avg_col="avg_amount", amount_col="amount"
    )
    assert result[0] == 0  # R$100 não é 3x acima de R$300


def test_flag_high_value_fraud_transaction(sample_transactions):
    result = flag_high_value_transaction(
        sample_transactions, client_avg_col="avg_amount", amount_col="amount"
    )
    assert result[1] == 1  # R$1500 é 5x acima de R$300 → fraude
    assert result[3] == 1  # R$5000 é 16x acima → fraude


def test_flag_unusual_location_same_city(sample_transactions):
    result = flag_unusual_location(sample_transactions)
    assert result[0] == 0  # São Paulo == São Paulo → normal


def test_flag_unusual_location_different_city(sample_transactions):
    result = flag_unusual_location(sample_transactions)
    assert result[1] == 1  # Rio != São Paulo → flag


def test_fraud_score_range(sample_transactions):
    sample_transactions["flag_high_value"] = flag_high_value_transaction(
        sample_transactions, client_avg_col="avg_amount", amount_col="amount"
    )
    sample_transactions["flag_unusual_location"] = flag_unusual_location(sample_transactions)
    scores = calculate_fraud_score(sample_transactions)
    assert scores.between(0, 100).all(), "Score deve estar entre 0 e 100"
