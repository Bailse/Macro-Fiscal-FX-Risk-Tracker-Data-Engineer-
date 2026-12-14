from datetime import date
from decimal import Decimal
from pathlib import Path

import pyarrow.parquet as pq

from src.extract.writer import get_high_watermark, write_bronze_parquet
from src.schemas.fx import FXRateRecord
from src.schemas.treasury import TreasuryDebtRecord


def test_get_high_watermark_returns_none_when_missing_or_empty(tmp_path: Path) -> None:
    assert get_high_watermark(tmp_path, "fx_rates") is None

    (tmp_path / "fx_rates").mkdir(parents=True)
    assert get_high_watermark(tmp_path, "fx_rates") is None


def test_get_high_watermark_returns_latest_valid_date(tmp_path: Path) -> None:
    dataset_dir = tmp_path / "treasury_debt"

    # Valid partitions
    for dt_str in ("2024-10-01", "2024-10-03"):
        part_dir = dataset_dir / f"dt={dt_str}"
        part_dir.mkdir(parents=True)
        (part_dir / "data.parquet").touch()

    # Empty partition (missing data.parquet) and invalid folder names should be ignored
    (dataset_dir / "dt=2024-10-10").mkdir(parents=True)
    invalid_dir = dataset_dir / "dt=not-a-date"
    invalid_dir.mkdir(parents=True)
    (invalid_dir / "data.parquet").touch()
    (dataset_dir / "unrelated_folder").mkdir(parents=True)

    assert get_high_watermark(tmp_path, "treasury_debt") == date(2024, 10, 3)


def test_write_bronze_parquet_returns_zero_for_empty_records(tmp_path: Path) -> None:
    count = write_bronze_parquet([], tmp_path, "fx_rates")
    assert count == 0
    assert not (tmp_path / "fx_rates").exists()


def test_write_bronze_parquet_partitions_by_date(tmp_path: Path) -> None:
    records = [
        FXRateRecord(
            record_date=date(2024, 10, 1),
            base="USD",
            quote="THB",
            rate=Decimal("32.45"),
        ),
        FXRateRecord(
            record_date=date(2024, 10, 1),
            base="USD",
            quote="JPY",
            rate=Decimal("143.82"),
        ),
        FXRateRecord(
            record_date=date(2024, 10, 2),
            base="USD",
            quote="THB",
            rate=Decimal("32.60"),
        ),
    ]

    written = write_bronze_parquet(records, tmp_path, "fx_rates")
    assert written == 3

    day1_file = tmp_path / "fx_rates" / "dt=2024-10-01" / "data.parquet"
    day2_file = tmp_path / "fx_rates" / "dt=2024-10-02" / "data.parquet"
    assert day1_file.exists()
    assert day2_file.exists()

    day1_table = pq.read_table(day1_file)
    day2_table = pq.read_table(day2_file)
    assert day1_table.num_rows == 2
    assert day2_table.num_rows == 1
    assert get_high_watermark(tmp_path, "fx_rates") == date(2024, 10, 2)


def test_write_bronze_parquet_is_idempotent(tmp_path: Path) -> None:
    records = [
        TreasuryDebtRecord(
            record_date=date(2024, 10, 1),
            tot_pub_debt_out_amt=Decimal("35464673929171.69"),
            debt_held_public_amt=Decimal("28307295932613.21"),
            intragov_hold_amt=Decimal("7157377996558.48"),
        )
    ]

    first_written = write_bronze_parquet(records, tmp_path, "treasury_debt")
    second_written = write_bronze_parquet(records, tmp_path, "treasury_debt")

    assert first_written == 1
    assert second_written == 1

    part_file = tmp_path / "treasury_debt" / "dt=2024-10-01" / "data.parquet"
    table = pq.read_table(part_file)
    assert table.num_rows == 1
    assert table.to_pylist()[0]["tot_pub_debt_out_amt"] == "35464673929171.69"
