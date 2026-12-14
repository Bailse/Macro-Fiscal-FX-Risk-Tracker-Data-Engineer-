from datetime import date, timedelta
from pathlib import Path

import httpx

from src.extract.fx import fetch_fx_rates
from src.extract.treasury import fetch_debt_to_penny, fetch_interest_rates
from src.extract.writer import get_high_watermark, write_bronze_parquet

DEFAULT_BRONZE_DIR = Path("data/bronze")


def run_extract(bronze_dir:Path , default_start: date) -> dict[str, int]:
    # Run the extract pipeline and return a summary of bytes written

    with httpx.Client(timeout=30.0) as client:
        wm_debt = get_high_watermark(bronze_dir, "treasury_debt")
        debt_records = fetch_debt_to_penny(wm_debt or default_start, client=client)
        debt_rows = write_bronze_parquet(debt_records, bronze_dir, "treasury_debt")

        wm_interest = get_high_watermark(bronze_dir, "treasury_interest")
        interest_records = fetch_interest_rates(wm_interest or default_start, client=client)
        interest_rows = write_bronze_parquet(interest_records, bronze_dir, "treasury_interest")

        wm_fx = get_high_watermark(bronze_dir, "fx_rates")
        fx_records = fetch_fx_rates(wm_fx or default_start, client=client)
        fx_rows = write_bronze_parquet(fx_records, bronze_dir, "fx_rates")

        return {
                "treasury_debt": debt_rows,
                "treasury_interest": interest_rows,
                "fx_rates": fx_rows,
        }

if __name__ == "__main__":
    default_start = date.today() - timedelta(days=365)
    summary = run_extract(DEFAULT_BRONZE_DIR, default_start)
    print(f"Extract complete: {summary}" )