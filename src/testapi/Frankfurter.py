import httpx
import json

url = 'https://api.frankfurter.dev/v2/rates'

params = {
    'base' : 'usd',
    'from' : '2026-01-01',
    'to' : '2026-12-11',
    'quotes' : 'EUR,GBP,JPY,THB,CNY',
}

response = httpx.get(url,params = params,timeout = 10.0)
response.raise_for_status()
payload = response.json()
print(json.dumps(payload,indent=2))