.PHONY: lint test extract transform app

lint:
	uv run ruff check .

test:
	uv run pytest

extract:
	uv run python -m src.extract.main

transform:
	cd dbt_project && uv run dbt build --profiles-dir .

app :
	uv run streamlit run app/streamlit_app.py

