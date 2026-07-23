"""
Geração de dados sintéticos de transações bancárias brasileiras.

Gera clientes e transações com padrões realistas, incluindo
fraudes injetadas propositalmente para treinar as regras de negócio.
"""

import os
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from faker import Faker
from faker.providers import bank

fake = Faker("pt_BR")
fake.add_provider(bank)

# ── Constantes de negócio ───────────────────────────────────────────
TRANSACTION_TYPES = ["PIX", "TED", "DOC", "BOLETO", "DEBITO", "CREDITO"]
BRAZILIAN_CITIES = [
    "São Paulo", "Rio de Janeiro", "Belo Horizonte", "Curitiba",
    "Porto Alegre", "Salvador", "Recife", "Fortaleza", "Manaus", "Goiânia",
]
FEBRABAN_BANKS = ["001", "033", "104", "237", "341", "356", "389", "422", "453", "745"]


@dataclass
class ClientProfile:
    """Perfil comportamental de um cliente para gerar transações realistas."""
    client_id: str
    cpf: str
    name: str
    city: str
    avg_transaction_value: float
    std_transaction_value: float
    preferred_transaction_types: list[str]
    bank_code: str
    agency: str
    account: str
    created_at: datetime = field(default_factory=datetime.now)


def _generate_cpf_masked() -> str:
    """Gera CPF mascarado (PII simulada - não é CPF real)."""
    digits = [random.randint(0, 9) for _ in range(11)]
    return f"{''.join(map(str, digits[:3]))}.{''.join(map(str, digits[3:6]))}.{''.join(map(str, digits[6:9]))}-{''.join(map(str, digits[9:]))}"


def generate_clients(n: int = 500) -> pd.DataFrame:
    """Gera n perfis de clientes com comportamento de transação definido."""
    clients = []
    for _ in range(n):
        avg_value = np.random.lognormal(mean=6.0, sigma=1.5)  # ~R$ 400 média
        profile = ClientProfile(
            client_id=fake.uuid4(),
            cpf=_generate_cpf_masked(),
            name=fake.name(),
            city=random.choice(BRAZILIAN_CITIES),
            avg_transaction_value=round(avg_value, 2),
            std_transaction_value=round(avg_value * 0.3, 2),
            preferred_transaction_types=random.sample(TRANSACTION_TYPES, k=random.randint(2, 4)),
            bank_code=random.choice(FEBRABAN_BANKS),
            agency=str(random.randint(1000, 9999)),
            account=str(random.randint(10000000, 99999999)),
        )
        clients.append(profile.__dict__)
    return pd.DataFrame(clients)


def generate_transactions(
    clients_df: pd.DataFrame,
    n: int = 50_000,
    fraud_rate: float = 0.02,
    days_back: int = 90,
) -> pd.DataFrame:
    """
    Gera n transações com padrões comportamentais por cliente.
    Injeta fraudes com base no fraud_rate informado.
    """
    transactions = []
    client_records = clients_df.to_dict("records")
    n_fraud = int(n * fraud_rate)

    for i in range(n):
        client = random.choice(client_records)
        is_fraud = i < n_fraud
        ts = datetime.now() - timedelta(
            days=random.randint(0, days_back),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )

        if is_fraud:
            # Padrão de fraude: valor muito acima da média + cidade diferente
            value = round(client["avg_transaction_value"] * random.uniform(4, 10), 2)
            city = random.choice([c for c in BRAZILIAN_CITIES if c != client["city"]])
        else:
            value = round(
                max(1.0, np.random.normal(
                    loc=client["avg_transaction_value"],
                    scale=client["std_transaction_value"],
                )),
                2,
            )
            city = client["city"]

        transactions.append({
            "transaction_id": fake.uuid4(),
            "client_id": client["client_id"],
            "amount": value,
            "transaction_type": random.choice(client["preferred_transaction_types"]),
            "origin_city": city,
            "destination_bank": random.choice(FEBRABAN_BANKS),
            "timestamp": ts.isoformat(),
            "is_fraud_injected": is_fraud,  # Ground truth para validação
        })

    df = pd.DataFrame(transactions)
    return df.sample(frac=1).reset_index(drop=True)  # Shuffle


def save_raw(clients_df: pd.DataFrame, transactions_df: pd.DataFrame) -> None:
    """Salva os dados brutos em formato Parquet na pasta /raw."""
    raw_path = Path("raw")
    raw_path.mkdir(exist_ok=True)
    clients_df.to_parquet(raw_path / "clients.parquet", index=False)
    transactions_df.to_parquet(raw_path / "transactions.parquet", index=False)
    print(f"[generate_data] {len(clients_df)} clientes e {len(transactions_df)} transações salvas em /raw")


if __name__ == "__main__":
    num_clients = int(os.getenv("NUM_CLIENTS", 500))
    num_transactions = int(os.getenv("NUM_TRANSACTIONS", 50_000))
    fraud_rate = float(os.getenv("FRAUD_RATE", 0.02))

    clients = generate_clients(num_clients)
    transactions = generate_transactions(clients, num_transactions, fraud_rate)
    save_raw(clients, transactions)
