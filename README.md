# Macro-Fiscal & FX Risk Tracker

An end-to-end Data Engineering pipeline tracking the relationship between **U.S. Treasury public debt / average bond interest rates** and **USD foreign exchange (FX) 30-day rolling volatility**, built with a minimal, zero-cost stack (`Python`, `Pydantic`, `DuckDB`, `Parquet`, `dbt-duckdb`, `GitHub Actions`, and `Streamlit`).
https://macro-fiscal-fx-risk-tracker.streamlit.app
---

## Learning Approach & AI-Assisted Workflow

This project was built as a hands-on **Data Engineering learning project** using an **AI-assisted pair-programming workflow**:

- **Core DE Fundamentals (Hands-On):** Focused on learning and implementing the end-to-end data pipeline myself—API pagination & retries (`httpx`), ingest-time schema validation (`Pydantic`), Medallion SQL modeling in `dbt-duckdb` (Date Spine + Forward-fill), idempotency (`delete+insert` + date-partitioned Parquet), automated testing (`pytest` + `dbt test`), pipeline observability (`ops.pipeline_runs`), and GitHub Actions CI.
- **AI as a Mentor, Not Autopilot:** Used AI in a strict mentor/pair-programming mode for core engineering tasks (discussing architecture, trade-offs, and syntax patterns before writing and debugging the code myself).
- **Scoped Delegation:** Delegated secondary presentation boilerplate (such as the Streamlit dashboard layout) to AI so I could concentrate my time on data modeling, data quality, and pipeline reliability.

---

## Architecture (Medallion)

```mermaid
flowchart LR
    A["U.S. Treasury & Frankfurter APIs"] --> B["Python Extractors + Pydantic"]
    B --> C["Bronze: Date-Partitioned Parquet (dt=YYYY-MM-DD)"]
    C --> D["Silver: dbt-duckdb Staging (Date Spine + Forward-Fill)"]
    D --> E["Gold: Star Schema & Rolling Volatility Mart"]
    E --> F["Streamlit Dashboard"]
    B -.-> G["Ops: ops.pipeline_runs (DuckDB)"]
    D -.-> G
```

### Data Layers
1. **Bronze (`data/bronze/`):** Immutable, date-partitioned Parquet files (`dt=YYYY-MM-DD/`) validated at ingest with `Pydantic` (`record_date <= today`, `rate > 0`, `tot_pub_debt_out_amt > 0`).
2. **Silver (`dbt_project/models/staging/`):** Type casting, deduplication, and calendar alignment via a daily `dim_date` spine with `LAST_VALUE(...) IGNORE NULLS` forward-fill.
3. **Gold (`dbt_project/models/marts/`):**
   - `fct_daily_debt`: Daily U.S. public debt and day-over-day change (`debt_change_1d`).
   - `fct_fx_rates`: Daily FX rates (`EUR`, `GBP`, `JPY`, `THB`, `CNY`) and `daily_return`.
   - `mart_macro_fx_volatility`: Joined macro-fiscal + FX mart with 30-day rolling return volatility (`STDDEV_SAMP` over 29 preceding rows + current row).
4. **Observability (`ops.pipeline_runs`):** Tracks `run_id`, `started_at`, `rows_extracted`, `rows_loaded`, `dbt_tests_passed`, `duration_ms`, and `status`.

---

## Quickstart

### Prerequisites
- Python `>=3.12`
- [`uv`](https://docs.astral.sh/uv/)

Install dependencies:
```bash
uv sync
```

### Running the Pipeline (`Makefile` / `uv`)

| Command | Equivalent `uv` Command | Description |
| :--- | :--- | :--- |
| `make extract` | `uv run python -m src.extract.main` | Extract incremental data from Treasury & Frankfurter APIs into Bronze Parquet |
| `make transform` | `cd dbt_project && uv run dbt build --profiles-dir .` | Build Silver & Gold models in `data/warehouse.duckdb` and run `dbt test` |
| `make test` | `uv run pytest` | Run unit, schema, and idempotency tests (`tests/`) |
| `make lint` | `uv run ruff check .` | Check code style and import sorting (`I001`) |
| `make app` | `uv run streamlit run app/streamlit_app.py` | Launch the interactive Streamlit dashboard |

To record a pipeline run into `ops.pipeline_runs` after `make transform`:
```bash
uv run python -m src.ops.pipeline_runs --status success
```

---

## Design Trade-offs

### 1. Date Spine + Forward-Fill (Financial Calendar Mismatch)
- **Problem:** U.S. Treasury debt data (`debt_to_penny`) updates on U.S. business days, `avg_interest_rates` updates monthly, and Frankfurter ECB FX rates update on European business days—leaving weekends and mismatched holidays with `NULL` values if joined directly.
- **Decision:** Generate a continuous daily `dim_date` spine in Silver and forward-fill missing FX rates using `LAST_VALUE(rate) IGNORE NULLS OVER (...)` (and join monthly interest rates via `DATE_TRUNC('month', record_date)`).
- **Trade-off:** Forward-filling assumes the last known market close holds over non-trading days, which keeps rolling 30-day windows aligned without dropping debt observations, at the cost of zero-return days on weekends/holidays.

### 2. Idempotency (Safe Re-runs)
- **Problem:** Re-running a daily pipeline on the same date or backfilling overlapping ranges must not create duplicate rows.
- **Decision:** Bronze writes overwrite the target `dt=YYYY-MM-DD/` partition, and dbt incremental models use `delete+insert` keyed on `record_date` (or `(record_date, base, quote)`).
- **Trade-off:** Slightly higher write amplification per partition than append-only, in exchange for deterministic, duplicate-free re-runs verified by `tests/test_ops.py`.

### 3. Why DuckDB & In-Repo Bronze?
- **Problem:** GitHub Actions runners are ephemeral—any local database created during a run disappears once the workflow finishes, and provisioning cloud warehouses adds cost and credential overhead.
- **Decision:** Commit small, compressed Bronze Parquet partitions back into Git (`data/bronze/`), and rebuild `data/warehouse.duckdb` deterministically on every CI run (or locally via `make transform`).
- **Trade-off:** Keeps infrastructure 100% free and zero-config, suitable for small/medium macro time-series datasets; would be replaced by object storage (e.g., S3/GCS) + MotherDuck/Snowflake if data volume grew to gigabytes.
