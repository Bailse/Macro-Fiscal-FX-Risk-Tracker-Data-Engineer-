.PHONY: lint test extract transform app

lint:
	uv run ruff check .

test:
	uv run pytest

