# 🏦 Fraud Risk Pipeline

![CI](https://github.com/gustuldo099-beep/fraud-risk-pipeline/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.11-blue?logo=python)
![dbt](https://img.shields.io/badge/dbt-1.8-orange?logo=dbt)
![Airflow](https://img.shields.io/badge/Airflow-2.9-017CEE?logo=apacheairflow)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)
![Streamlit](https://img.shields.io/badge/Streamlit-1.35-FF4B4B?logo=streamlit)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker)
![License](https://img.shields.io/badge/License-MIT-green)

Pipeline de dados para **detecção de fraude e risco de crédito** em transações bancárias simuladas, com contexto brasileiro (cidades, bancos Febraban, valores em BRL).

Projeto de portfólio demonstrando engenharia de dados moderna — do dado bruto ao dashboard — com as ferramentas usadas no mercado financeiro.

---

## 🎯 O que o projeto faz

1. **Gera** 50.000 transações sintéticas com Faker + NumPy, incluindo fraudes injetadas com padrão controlado
2. **Ingere** os dados em PostgreSQL via Parquet (formato colunar)
3. **Transforma** com dbt em 3 camadas: staging → intermediate → marts
4. **Detecta** anomalias aplicando regras de negócio (alto valor, localização incomum, horário suspeito)
5. **Calcula** score de risco de crédito por cliente (0–100)
6. **Expõe** via API REST (FastAPI) e Dashboard interativo (Streamlit)
7. **Orquestra** tudo com Apache Airflow, rodando diariamente

---

## 🛠 Stack

| Camada | Tecnologia |
|---|---|
| Geração de dados | Python 3.11, Faker, NumPy |
| Armazenamento | PostgreSQL 16, Parquet |
| Transformação | dbt 1.8 (staging → intermediate → marts) |
| Orquestração | Apache Airflow 2.9 |
| API | FastAPI + Pydantic v2 |
| Dashboard | Streamlit + Plotly |
| Infraestrutura | Docker, Docker Compose |
| Testes | Pytest, dbt tests (not_null, unique, accepted_values) |
| Qualidade de código | Ruff (lint + format) |
| CI/CD | GitHub Actions |

---

## 🚀 Rodando o projeto

**Pré-requisitos:** Docker, Docker Compose e Make instalados.

```bash
# 1. Clone e configure
git clone https://github.com/gustuldo099-beep/fraud-risk-pipeline
cd fraud-risk-pipeline
cp .env.example .env

# 2. Suba o ambiente
make build
make up

# 3. Gere os dados e rode o pipeline
make seed
make dbt-run

# 4. Valide com testes
make test
```

### Acessos

| Serviço | URL | Credenciais |
|---|---|---|
| Airflow | http://localhost:8082 | admin / admin |
| API Swagger | http://localhost:8000/docs | — |
| Dashboard | http://localhost:8501 | — |

---

## 📐 Arquitetura

```
Faker/NumPy → Parquet (/raw) → PostgreSQL (raw.*)
                                      ↓
                               dbt (staging → intermediate → marts)
                                      ↓
                     ┌────────────────┴────────────────┐
                 FastAPI                           Streamlit
              /docs Swagger                       Dashboard
              :8000                               :8501
                                      ↑
                               Apache Airflow
                            (orquestra diariamente)
```

### Camadas dbt

| Camada | Materialização | Responsabilidade |
|---|---|---|
| `staging` | View | Limpeza e tipagem dos dados brutos |
| `intermediate` | Ephemeral | Flags de fraude e métricas por cliente |
| `marts` | Table | Dados prontos para API e dashboard |

### Regras de detecção de fraude

| Flag | Condição | Peso |
|---|---|---|
| Alto valor | `amount > avg_cliente × 3` | 50 |
| Localização incomum | `origin_city ≠ home_city` | 30 |
| Horário incomum | `00h – 04h` | 20 |

Score final clipado entre 0–100. Transações com score ≥ 50 são classificadas como **alto risco**.

---

## 🧪 Testes

```bash
make test      # pytest com cobertura (mínimo 80%)
make lint      # ruff check
make ci        # lint + test (simula o pipeline CI)
make dbt-test  # testes de qualidade de dados
```

Cobertura mínima exigida: **80%** (configurado no `pyproject.toml`).

---

## 📁 Estrutura do projeto

```
fraud-risk-pipeline/
├── src/
│   ├── ingestion/          # Geração de dados sintéticos e carga no PostgreSQL
│   ├── transformations/    # Regras de fraude e score de risco (Python puro, testável)
│   └── api/                # FastAPI — 4 endpoints de risco e fraude
├── dbt/
│   └── models/
│       ├── staging/        # Limpeza e tipagem
│       ├── intermediate/   # Flags e métricas comportamentais
│       └── marts/          # Tabelas finais para consumo
├── airflow/dags/           # DAG com 5 tasks encadeadas
├── dashboard/              # Streamlit com filtros, gráficos e tabela de risco
├── tests/
│   ├── unit/               # Testes sem banco (rápidos, rodam no CI)
│   └── integration/        # Testes com banco real
├── infra/                  # Dockerfiles e init.sql
├── docs/                   # Arquitetura e guia de execução
├── docker-compose.yml
├── Makefile
└── pyproject.toml
```

---

## 📄 Licença

MIT — sinta-se livre para usar como referência ou base para seus próprios projetos.
