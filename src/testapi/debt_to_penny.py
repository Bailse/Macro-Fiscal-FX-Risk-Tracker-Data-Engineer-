import json
import httpx

#debt to penny api
url = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/debt_to_penny"
params = {
    "page[size]":3,
    "sort": "record_date",
    "limit" : 1
}


response = httpx.get(url ,params = params, timeout = 10.0)
response.raise_for_status()

payload = response.json()
print(json.dumps(payload,indent=2))



