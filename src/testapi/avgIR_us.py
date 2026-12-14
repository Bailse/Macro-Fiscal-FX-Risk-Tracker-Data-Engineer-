import json

import httpx

# avg_interest_rates api


url = "https://api.fiscaldata.treasury.gov/services/api/fiscal_service/v2/accounting/od/avg_interest_rates"
params = {
    "page[size]": 3,
    "sort": "record_date",
}

response = httpx.get(url, params=params, timeout=10.0)
response.raise_for_status()

payload = response.json()
print(json.dumps(payload, indent=2))
