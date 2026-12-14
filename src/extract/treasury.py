import time
from contextlib import nullcontext
from datetime import date

import httpx

from src.schemas.treasury import (
    TreasuryDebtRecord,
    TreasuryInterestRecord,
    TreasuryResponse,
)

URL = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service"
DEBT_ENDPOINT = "/v2/accounting/od/debt_to_penny"
INTEREST_ENDPOINT = "/v2/accounting/od/avg_interest_rates"
max_retries = 5
base_delay = 2.0

def get_with_retry(
    client : httpx.Client,
    url:str,
    params: dict[str,str | int] | None = None ,
    headers: dict[str,str] | None = None ,
) -> httpx.Response :
    for attempt in range(max_retries+1) :
        try : 
            res = client.get(url=url, params=params, headers=headers)
            status_code = res.status_code
            if (status_code == 429 or status_code >= 500) and attempt < max_retries :
                time.sleep(base_delay * (2**attempt))
                continue

            res.raise_for_status()
            return res

        except httpx.TransportError :
            if attempt < max_retries :
                time.sleep(base_delay * (2**attempt))
                continue
            raise
    raise RuntimeError(f"Failed to fetch {url} after {max_retries} attempts")


def _fetch_paginated[T](endpoint: str , model : type[T], start_date: date, end_date: date | None = None ,  client: httpx.Client | None = None) -> list[T] :
    if end_date is not None and end_date < start_date:
        raise ValueError("end_date must be >= start_date")

    filter_str = f"record_date:gte:{start_date.isoformat()}"
    if end_date is not None:
        filter_str += f",record_date:lte:{end_date.isoformat()}"

    cm = nullcontext(client) if client is not None else httpx.Client(timeout=30.0)
    with cm as http_client:
        all_records : list[T] = []
        page_num = 1
        while True :

            params: dict[str, str | int] = {
                "filter": filter_str,
                "page[size]": 1000,
                "page[number]": page_num,
                "sort": "record_date",
            }

            res = get_with_retry(http_client, f"{URL}{endpoint}",params=params) # check connection
            parsed = TreasuryResponse[model].model_validate(res.json()) # parse response from schema class 
            all_records.extend(parsed.data) # extend fix the list in list to a normal list [[1,2],3] -> [1,2,3]
            if page_num >= parsed.meta.total_pages :
                break
            page_num += 1
        return all_records

    
def fetch_debt_to_penny(start_date: date, end_date: date | None = None, client: httpx.Client | None = None) -> list[TreasuryDebtRecord]:
    return _fetch_paginated(DEBT_ENDPOINT, TreasuryDebtRecord, start_date, end_date, client)    

def fetch_interest_rates(start_date: date, end_date: date | None = None, client: httpx.Client | None = None) -> list[TreasuryInterestRecord]:
    return _fetch_paginated(INTEREST_ENDPOINT, TreasuryInterestRecord, start_date, end_date, client)