.PHONY: help install test test-cov run docker-build docker-run docker-run-postgres clean lint format

help:
	@echo "MCP CRM Server - Available commands:"
	@echo ""
	@echo "  make install          - Install dependencies"
	@echo "  make test             - Run tests"
	@echo "  make test-cov         - Run tests with coverage"
	@echo "  make run              - Run the MCP server"
	@echo "  make docker-build     - Build Docker image"
	@echo "  make docker-run       - Run with Docker (SQLite)"
	@echo "  make docker-run-pg    - Run with Docker (PostgreSQL)"
	@echo "  make clean            - Clean generated files"
	@echo ""

install:
	pip install -r requirements.txt

test:
	pytest -v

test-cov:
	pytest -v --cov=src --cov-report=html --cov-report=term

run:
	python -m src.server

docker-build:
	docker build -t mcp-crm-server .

docker-run: docker-build
	docker run -i --rm \
		-e DB_TYPE=sqlite \
		-v $(PWD)/data:/app/data \
		-v $(PWD)/faiss_index:/app/faiss_index \
		mcp-crm-server

docker-run-pg:
	docker-compose up mcp-crm-postgres

docker-run-sqlite:
	docker-compose up mcp-crm-sqlite

clean:
	rm -rf __pycache__
	rm -rf .pytest_cache
	rm -rf htmlcov
	rm -rf .coverage
	rm -rf *.egg-info
	rm -rf build dist
	find . -type d -name __pycache__ -exec rm -rf {} +
	find . -type f -name "*.pyc" -delete
	find . -type f -name "*.pyo" -delete
	find . -type f -name "*.pyd" -delete
	find . -type f -name ".coverage" -delete

format:
	black src tests
	isort src tests

lint:
	flake8 src tests
	pylint src
