# Como Rodar o Projeto

## Pré-requisitos

- Docker e Docker Compose instalados
- Git
- Make (Linux/macOS nativo; Windows: instalar via [Chocolatey](https://chocolatey.org/) com `choco install make`)

## Subindo o Ambiente

```bash
# 1. Clone o repositório
git clone https://github.com/gustuldo099-beep/fraud-risk-pipeline
cd fraud-risk-pipeline

# 2. Configure as variáveis de ambiente
cp .env.example .env
# Edite o .env se quiser mudar senhas ou portas

# 3. Construa as imagens e suba tudo
make build
make up

# 4. Aguarde o Postgres ficar saudável (~15s) e inicialize os dados
make seed

# 5. Execute o pipeline dbt
make dbt-run
make dbt-test
```

## Acessando os Serviços

| Serviço    | URL                          | Credenciais          |
|------------|------------------------------|----------------------|
| Airflow    | http://localhost:8082        | admin / admin        |
| API Swagger| http://localhost:8000/docs   | —                    |
| Dashboard  | http://localhost:8501        | —                    |
| PostgreSQL | localhost:5432               | ver `.env`           |

## Rodando o Pipeline pelo Airflow

1. Acesse http://localhost:8082
2. Ative a DAG `fraud_risk_pipeline`
3. Clique em **Trigger DAG** para rodar manualmente
4. Acompanhe as tasks: `extract_data → validate_raw_data → load_to_postgres → dbt_run → dbt_test`

## Rodando os Testes

```bash
# Testes unitários (sem banco)
make test

# Lint
make lint

# Lint + testes juntos (igual ao CI)
make ci
```

## Parando o Ambiente

```bash
make down   # Para os containers e remove volumes
```

## Estrutura de Diretórios

```
fraud-risk-pipeline/
├── src/
│   ├── ingestion/          # Geração de dados e carga no PostgreSQL
│   ├── transformations/    # Regras de fraude e score de risco (Python puro)
│   └── api/                # FastAPI — endpoints de risco e fraude
├── dbt/
│   └── models/
│       ├── staging/        # Limpeza e tipagem dos dados brutos
│       ├── intermediate/   # Lógica de negócio (flags, métricas por cliente)
│       └── marts/          # Tabelas finais consumidas pela API e dashboard
├── airflow/
│   └── dags/               # DAG do pipeline completo
├── dashboard/              # Streamlit — visualização interativa
├── tests/
│   ├── unit/               # Testes sem banco (rápidos, rodam no CI)
│   └── integration/        # Testes com banco real
├── infra/                  # Dockerfiles e init.sql
├── docs/                   # Esta documentação
├── docker-compose.yml
├── Makefile
└── pyproject.toml
```

## Troubleshooting

**`dbt run` falha com "relation does not exist"**
Execute `make seed` antes — o dbt depende das tabelas `raw.clients` e `raw.transactions` existirem.

**Airflow trava em "queued" sem executar**
O scheduler pode demorar ~30s para iniciar. Aguarde e recarregue a página.

**Porta 5432 já em uso**
Edite o `.env` e o `docker-compose.yml` mudando a porta exposta do Postgres (ex: `5433:5432`).
