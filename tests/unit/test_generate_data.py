"""Testes unitários para o gerador de dados sintéticos."""

import pandas as pd
from src.ingestion.generate_data import generate_clients, generate_transactions


def test_generate_clients_returns_correct_count():
    df = generate_clients(n=10)
    assert len(df) == 10


def test_generate_clients_required_columns():
    df = generate_clients(n=5)
    required = {"client_id", "cpf", "name", "city", "avg_transaction_value"}
    assert required.issubset(set(df.columns))


def test_generate_transactions_fraud_rate():
    clients = generate_clients(n=50)
    transactions = generate_transactions(clients, n=1000, fraud_rate=0.05)
    fraud_count = transactions["is_fraud_injected"].sum()
    # Aceita ±1% de tolerância
    assert 40 <= fraud_count <= 60, f"Esperado ~50 fraudes, obtido {fraud_count}"


def test_generate_transactions_no_negative_amounts():
    clients = generate_clients(n=20)
    transactions = generate_transactions(clients, n=500)
    assert (transactions["amount"] > 0).all()
