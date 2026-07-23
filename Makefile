.PHONY: help build up down logs test lint format seed

# ── Help ────────────────────────────────────────────────────────────
help:
	@echo "fraud-risk-pipeline — comandos disponíveis:"
	@echo ""
	@echo "  make build        Constrói as imagens Docker"
	@echo "  make up           Sobe todo o ambiente (docker-compose up)"
	@echo "  make down         Para e remove os containers"
	@echo "  make logs         Exibe logs em tempo real"
	@echo "  make seed         Gera dados sintéticos e carrega no banco"
	@echo "  make dbt-run      Executa os modelos dbt"
	@echo "  make dbt-test     Roda os testes de qualidade dbt"
	@echo "  make test         Roda os testes unitários com pytest"
	@echo "  make lint         Verifica o código com ruff"
	@echo "  make format       Formata o código com ruff"
	@echo "  make ci           Roda lint + test (simula o pipeline CI)"

# ── Docker ──────────────────────────────────────────────────────────
build:
	docker compose build

up:
	docker compose up -d

down:
	docker compose down -v

logs:
	docker compose logs -f

# ── Data ────────────────────────────────────────────────────────────
seed:
	docker compose exec api python -m src.ingestion.generate_data
	docker compose exec api python -m src.ingestion.load_raw

# ── dbt ─────────────────────────────────────────────────────────────
dbt-run:
	docker compose exec airflow-scheduler dbt run --project-dir /opt/airflow/dbt

dbt-test:
	docker compose exec airflow-scheduler dbt test --project-dir /opt/airflow/dbt

# ── Qualidade ───────────────────────────────────────────────────────
test:
	pytest --cov=src --cov-report=term-missing

lint:
	ruff check src/ tests/

format:
	ruff format src/ tests/

ci: lint test
