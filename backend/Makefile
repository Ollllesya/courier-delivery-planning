.PHONY: help dev db db-stop migrate seed create-dispatcher reset empty cleanup-cache reset-geocode-cache osm-graph run dev-phone docker-up docker-down docker-seed test lint format openapi

help: ## Показати список команд
	@grep -E '^[a-z-]+:.*##' Makefile | sed 's/:.*##/ —/'

dev: db migrate seed ## Усе одразу: база, міграції, демо-дані і сервер на http://127.0.0.1:8000
	$(MAKE) run

db: ## Запустити PostgreSQL у Docker
	docker compose up -d --wait db

db-stop: ## Зупинити PostgreSQL (дані зберігаються)
	docker compose stop db

migrate: ## Застосувати міграції бази даних
	uv run alembic upgrade head

seed: ## Заповнити базу демо-даними (повторний запуск нічого не дублює)
	uv run python -m app.seed.seed

create-dispatcher: ## Створити обліковий запис диспетчера (питає логін, ПІБ, пароль)
	uv run python -m app.cli.create_dispatcher

reset: ## Видалити всі дані бази й заповнити демо-даними заново
	uv run alembic downgrade base
	uv run alembic upgrade head
	uv run python -m app.seed.seed

dev-phone: db migrate ## Те саме, що dev, але сервер видно в домашній Wi-Fi (для справжнього iPhone). Лише в довіреній мережі!
	@echo "Сервер відкрито для вашої Wi-Fi (0.0.0.0:8000). Адреса Mac: Налаштування -> Wi-Fi -> Деталі. Після тесту запускайте звичайний make dev."
	uv run uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

empty: ## Очистити посилки, плани й кур'єрів (диспетчер, типи, склад, кеш лишаються); питає підтвердження
	uv run python -m app.cli.empty_database

cleanup-cache: ## Видалити прострочені записи кешу геокодера (також робиться при старті сервера й раз на добу)
	uv run python -m app.cli.cleanup_geocode_cache

reset-geocode-cache: ## Видалити ВСІ записи кешу геокодера (наступне геокодування знову піде в Google)
	uv run python -m app.cli.reset_geocode_cache

osm-graph: ## Завантажити графи доріг OpenStreetMap для сортувального центру (потрібен інтернет; оновлювати раз на кілька місяців)
	uv run python -m app.cli.osm_graph

docker-up: ## База і сервер у контейнерах (образ перебудовується); сервер на http://127.0.0.1:8000. Не поєднувати з make dev (той самий порт)
	docker compose up -d --build --wait

docker-down: ## Зупинити й прибрати контейнери бази й сервера (дані бази в томі лишаються)
	docker compose down

docker-seed: ## Заповнити базу демо-даними з контейнера сервера
	docker compose exec backend python -m app.seed.seed

run: ## Запустити сервер на http://127.0.0.1:8000 (документація: /docs)
	uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

test: ## Запустити тести
	uv run pytest

lint: ## Перевірити код: ruff (стиль) і mypy (типи)
	uv run ruff check .
	uv run ruff format --check .
	uv run mypy app

format: ## Автоматично виправити форматування
	uv run ruff check --fix .
	uv run ruff format .

openapi: ## Зберегти опис API у openapi.json (знімок схеми застосунку)
	uv run python -m app.cli.export_openapi
