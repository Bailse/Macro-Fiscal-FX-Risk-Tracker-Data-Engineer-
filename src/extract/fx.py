from contextlib import nullcontext
from datetime import date

import httpx
from pydantic import TypeAdapter

from src.extract.treasury import get_with_retry
from src.schemas.fx import FXRateRecord

FX_URL = "https://api.frankfurter.dev/v2/rates"
DEFAULT_QUOTES = "EUR,GBP,JPY,THB,CNY"
HEADERS = {"Accept-Encoding": "gzip, deflate"}

def fetch_fx_rates(
    start_date : date,
    end_date : date | None = None,
    client : httpx.Client | None = None,
) -> list[FXRateRecord] :
    if end_date is not None and end_date < start_date:
        raise ValueError("end_date must be >= start_date")
    
    params : dict[str, str | int] = {
        "base" : "USD",
        "quotes" : DEFAULT_QUOTES,
        "from" : start_date.isoformat(),
    }
    if end_date is not None :
        params["to"] = end_date.isoformat()
    
    cm = nullcontext(client) if client is not None else httpx.Client(timeout=30.0)
    with cm as http_client:

        res = get_with_retry(http_client, FX_URL, headers=HEADERS, params=params)
        
        adapter = TypeAdapter(list[FXRateRecord])

        return adapter.validate_python(res.json())
        


