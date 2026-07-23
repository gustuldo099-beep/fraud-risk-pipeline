# Arquitetura do Pipeline

## Visão Geral

```
┌─────────────────────────────────────────────────────────────┐
│                      Apache Airflow                         │
│  extract_data → validate_raw → load_postgres → dbt_run → dbt_test  │
└────────────────────────────┬────────────────────────────────┘
                             │ orquestra
          ┌──────────────────▼──────────────────────┐
          │                                         │
  ┌───────▼───────┐                        ┌────────▼────────┐
  │ generate_data │                        │    load_raw     │
  │ Faker + NumPy │                        │  SQLAlchemy     │
  │ → Parquet/raw │                        │  → raw.*        │
  └───────────────┘                        └────────┬────────┘
                                                    │
                                           ┌────────▼────────┐
                                           │      dbt        │
                                           │  staging views  │
                                           │  intermediate   │
                                           │  marts (tables) │
                                           └────────┬────────┘
                                                    │
                              ┌─────────────────────┼──────────────────┐
                              │                     │                  │
                     ┌────────▼───────┐    ┌────────▼───────┐         │
                     │   FastAPI      │    │   Streamlit    │         │
                     │  /docs Swagger │    │   Dashboard    │         │
                     │  4 endpoints   │    │   localhost:   │         │
                     │  :8000         │    │   8501         │         │
                     └────────────────┘    └────────────────┘         │
                                                                       │
                                                              PostgreSQL│
                                                              schemas: │
                                                              raw      │
                                                              staging  │
                                                              marts ───┘
```

## Camadas de Dados

| Camada | Schema | Materialização | Responsabilidade |
|---|---|---|---|
| Raw | `raw.*` | Tabela (via Python) | Dados brutos sem transformação |
| Staging | `staging.*` | View (dbt) | Limpeza, tipagem, renomeação |
| Intermediate | — | Ephemeral (dbt) | Lógica de negócio intermediária |
| Marts | `marts.*` | Table (dbt) | Dados prontos para API e dashboard |

## Regras de Detecção de Fraude

Aplicadas em `dbt/models/intermediate/int_fraud_flags.sql`:

| Flag | Condição | Peso no Score |
|---|---|---|
| Alto valor | `amount > avg_cliente * 3` | 50 |
| Localização incomum | `origin_city != home_city` | 30 |
| Horário incomum | `hora entre 00h e 04h` | 20 |

**Score final**: soma dos pesos, clipado entre 0–100. Transações com score ≥ 50 são classificadas como alto risco.

## Score de Risco de Crédito

Calculado em `dbt/models/marts/mart_risk_score.sql`:

| Fator | Contribuição |
|---|---|
| Baseline neutro | +50 |
| Cada flag de fraude no histórico | +8 (máx. 40) |
| Coeficiente de variação > 1.5 | +10 |
| Ticket médio > R$ 10.000 | +5 |

**Labels**: Baixo (0–39) · Médio (40–69) · Alto (70–100)

## Decisões de Design

**Por que dbt e não transformações em Python?**
dbt trata SQL como código: versionamento, testes automáticos (`not_null`, `unique`, `accepted_values`), documentação de linhagem e reexecução incremental. Um script Python faz a transformação; o dbt garante que ela está certa e documentada.

**Por que Parquet e não CSV?**
Parquet é colunar, comprimido e tipado. Um arquivo de 50.000 transações em CSV ocupa ~8MB; em Parquet, ~1.5MB. Em bancos reais, essa diferença é de GB para MB.

**Por que dados sintéticos e não Kaggle?**
O projeto roda com `docker-compose up` sem conta em serviço externo. O gerador com Faker usa contexto brasileiro (cidades, bancos Febraban) e injeta fraudes com padrão controlado — o que permite validar as regras de negócio com ground truth conhecido.
