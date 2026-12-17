from datetime import date
from decimal import Decimal
from pathlib import Path

import duckdb
import pyarrow.parquet as pq
import pytest

from src.extract.main import run_extract
from src.ops.pipeline_runs import record_pipeline_run
from src.schemas.fx import FXRateRecord
from src.schemas.treasury import TreasuryDebtRecord, TreasuryInterestRecord


def _count_parquet_rows(bronze_dir: Path) -> int:
    return sum(
        pq.read_table(parquet_file).num_rows
        for parquet_file in bronze_dir.rglob("data.parquet")
    )


def test_record_pipeline_run_creates_table_and_inserts_metrics(tmp_path: Path) -> None:
    db_path = tmp_path / "warehouse.duckdb"

    run_id = record_pipeline_run(
        db_path=db_path,
        rows_extracted=120,
        rows_loaded=115,
        dbt_tests_passed=18,
        duration_ms=540,
        status="success",
    )

    with duckdb.connect(str(db_path), read_only=True) as con:
        rows = con.execute(
            """
            SELECT
                run_id,
                started_at,
                rows_extracted,
                rows_loaded,
                dbt_tests_passed,
                duration_ms,
                status
            FROM ops.pipeline_runs
            """
        ).fetchall()

    assert len(rows) == 1
    row = rows[0]
    assert row[0] == run_id
    assert row[1] is not None
    assert row[2:] == (120, 115, 18, 540, "success")


def test_record_pipeline_run_appends_multiple_runs(tmp_path: Path) -> None:
    db_path = tmp_path / "warehouse.duckdb"

    first_run_id = record_pipeline_run(
        db_path=db_path,
        rows_extracted=50,
        rows_loaded=50,
        dbt_tests_passed=18,
        duration_ms=300,
        status="success",
    )
    second_run_id = record_pipeline_run(
        db_path=db_path,
        rows_extracted=10,
        rows_loaded=10,
        dbt_tests_passed=18,
        duration_ms=210,
        status="success",
    )

    with duckdb.connect(str(db_path), read_only=True) as con:
        run_ids = [
            row[0]
            for row in con.execute(
                "SELECT run_id FROM ops.pipeline_runs ORDER BY started_at"
            ).fetchall()
        ]

    assert first_run_id != second_run_id
    assert len(run_ids) == 2
    assert set(run_ids) == {first_run_id, second_run_id}


def test_run_extract_is_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    sample_debt = [
        TreasuryDebtRecord(
            record_date=date(2024, 10, 1),
            tot_pub_debt_out_amt=Decimal("35464673929171.69"),
            debt_held_public_amt=Decimal("28307295932613.21"),
            intragov_hold_amt=Decimal("7157377996558.48"),
        )
    ]
    sample_interest = [
        TreasuryInterestRecord(
            record_date=date(2024, 9, 30),
            security_type_desc="Marketable",
            security_desc="Treasury Bills",
            avg_interest_rate_amt=Decimal("5.125"),
        )
    ]
    sample_fx = [
        FXRateRecord(
            record_date=date(2024, 10, 1),
            base="USD",
            quote="THB",
            rate=Decimal("32.45"),
        ),
        FXRateRecord(
            record_date=date(2024, 10, 1),
            base="USD",
            quote="EUR",
            rate=Decimal("0.90"),
        ),
    ]

    monkeypatch.setattr(
        "src.extract.main.fetch_debt_to_penny",
        lambda start_date, client=None: sample_debt,
    )
    monkeypatch.setattr(
        "src.extract.main.fetch_interest_rates",
        lambda start_date, client=None: sample_interest,
    )
    monkeypatch.setattr(
        "src.extract.main.fetch_fx_rates",
        lambda start_date, client=None: sample_fx,
    )

    first_summary = run_extract(tmp_path, date(2024, 10, 1))
    rows_after_first = _count_parquet_rows(tmp_path)

    second_summary = run_extract(tmp_path, date(2024, 10, 1))
    rows_after_second = _count_parquet_rows(tmp_path)

    assert first_summary == {
        "treasury_debt": 1,
        "treasury_interest": 1,
        "fx_rates": 2,
    }
    assert second_summary == first_summary
    assert rows_after_first == 4
    assert rows_after_second == rows_after_first
