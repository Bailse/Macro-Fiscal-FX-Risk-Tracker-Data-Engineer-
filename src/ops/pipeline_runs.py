import argparse
import json
import uuid
from datetime import UTC, datetime
from pathlib import Path

import duckdb


def record_pipeline_run(
    db_path: Path,
    rows_extracted: int,
    rows_loaded: int,
    dbt_tests_passed: int,
    duration_ms: int,
    status: str,
) -> str:
    run_id = str(uuid.uuid4())  
    started_at = datetime.now(UTC)

    with duckdb.connect(str(db_path)) as con:
        con.execute("CREATE SCHEMA IF NOT EXISTS ops;")
        con.execute("""
            CREATE TABLE IF NOT EXISTS ops.pipeline_runs (
                run_id VARCHAR PRIMARY KEY,
                started_at TIMESTAMPTZ,
                rows_extracted INTEGER,
                rows_loaded INTEGER,
                dbt_tests_passed INTEGER,
                duration_ms INTEGER,
                status VARCHAR
            );
        """)
        con.execute(
            "INSERT INTO ops.pipeline_runs VALUES (?, ?, ?, ?, ?, ?, ?);",  
            [run_id, started_at, rows_extracted, rows_loaded, dbt_tests_passed, duration_ms, status], 
        )
    return run_id


def count_dbt_tests_passed(run_results_path: Path) -> int:
    if not run_results_path.exists():
        return 0
    data = json.loads(run_results_path.read_text())
    return sum(
        1 for r in data.get("results", [])
        if r.get("unique_id", "").startswith("test.") and r.get("status") == "pass"
    )


    # import api data into pipeline db
    
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--status", default="success")
    parser.add_argument("--db-path", type=Path, default=Path("data/warehouse.duckdb"))
    parser.add_argument(
        "--run-results", type=Path, default=Path("dbt_project/target/run_results.json")
    )
    args = parser.parse_args()

    tests_passed = count_dbt_tests_passed(args.run_results)
    run_id = record_pipeline_run(
        db_path=args.db_path,
        rows_extracted=0,   # หรือรับผ่าน --rows-extracted / อ่านจากไฟล์สรุป
        rows_loaded=0,      # หรือ query COUNT(*) จาก Gold table ถ้ามีไฟล์ .duckdb
        dbt_tests_passed=tests_passed,
        duration_ms=0,
        status=args.status,
    )
    print(f"Recorded pipeline run: {run_id} (tests_passed={tests_passed})")
    