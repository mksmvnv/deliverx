.PHONY: run check fix test

SRC ?= src

# Application

all: fix check run

run:
	uv run python -m $(SRC).bot

# Tests

test:
	uv run python -m unittest discover -s tests -v

# Code quality

check:
	uv run ruff check $(SRC)
	uv run mypy $(SRC)

fix:
	uv run ruff format $(SRC)
	uv run ruff check --fix $(SRC)


# Docker
.PHONY: docker-build docker-rebuild docker-run docker-stop docker-logs docker-clean

docker-build:
	docker compose build

docker-rebuild:
	docker compose down
	docker compose build
	docker compose up -d

docker-run:
	docker compose up -d

docker-stop:
	docker compose down

docker-logs:
	docker compose logs -f

docker-clean:
	docker compose down -v

docker-restart:
	docker compose restart
