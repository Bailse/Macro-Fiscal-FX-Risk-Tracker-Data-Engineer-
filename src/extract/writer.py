from collections import defaultdict
from datetime import date
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

# get name from folder 
# append in list and find max of date


def get_high_watermark(bronze_dir: Path, dataset : str) -> date | None:
    
    dataset_dir_path = Path(bronze_dir/dataset)
    
    if not dataset_dir_path.exists() :
        return None
    
    filedate = []

    for item in dataset_dir_path.iterdir() :
        if item.is_dir() and item.stem.startswith("dt=") and (item/"data.parquet").exists():
            file_date = item.stem.removeprefix("dt=")
            try :
                datetime = date.fromisoformat(file_date)
                filedate.append(datetime)
            except ValueError :
                print(f"Warning: Invalid date format '{file_date}' in dataset '{dataset}'. Skipping.")
                continue


    return max(filedate , default=None)       
        

def write_bronze_parquet(records, bronze_dir : Path , dataset : str) -> int :
    
    if not records :
        return 0
    
    grouped = defaultdict(list)
    for record in records :
        
        dt = record.record_date
        grouped[dt].append(record.model_dump(mode = "json"))

    for dt , rows in grouped.items() :
        parts_dir = bronze_dir / dataset / f"dt={dt.isoformat()}" # file path
        parts_dir.mkdir(parents=True, exist_ok=True) # make folder

        table = pa.Table.from_pylist(rows) #create table
        out_path = parts_dir / "data.parquet"
        pq.write_table(table,out_path) # write table to parquet file

        
    return len(records)
