from datetime import date, timedelta
from pydantic import ValidationError
from src.schemas.fx import FXRateRecord
from src.schemas.treasury import  TreasuryDebtRecord , TreasuryInterestRecord , TreasuryResponse
import pytest

TOMORROW = str(date.today() + timedelta(days=1))

# --- 1. Treasury Debt Payloads ---
VALID_DEBT = {
    "record_date": "2024-10-01",
    "tot_pub_debt_out_amt": "35464673929171.69",
    "debt_held_public_amt": "28307295932613.21",
    "intragov_hold_amt": "7157377996558.48",
}
VALID_DEBT_NULL_OPTIONALS = {
    **VALID_DEBT,  # คัดลอกค่าปกติ แล้วทับเฉพาะ optional fields
    "debt_held_public_amt": "null",
    "intragov_hold_amt": "   ",
}
VALID_DEBT_RESPONSE = {
    "data": [VALID_DEBT, VALID_DEBT_NULL_OPTIONALS],
    "meta": {"total-count": 2, "total-pages": 1},
}
INVALID_DEBT_CASES = [
    {**VALID_DEBT, "record_date": TOMORROW},          # วันที่ในอนาคต
    {**VALID_DEBT, "tot_pub_debt_out_amt": "0"},      # ต้อง > 0 (gt=0)
    {**VALID_DEBT, "tot_pub_debt_out_amt": "-100.5"}, # ติดลบ
    {**VALID_DEBT, "tot_pub_debt_out_amt": "null"},   # ฟิลด์บังคับห้ามเป็น null
    {**VALID_DEBT, "debt_held_public_amt": "-1"},     # optional แต่ห้ามติดลบ (ge=0)
]

# --- 2. Treasury Interest Payloads ---
VALID_INTEREST = {
    "record_date": "2024-09-30",
    "security_type_desc": "Marketable",
    "security_desc": "Treasury Bills",
    "avg_interest_rate_amt": "5.214",
}
VALID_INTEREST_ZERO = {**VALID_INTEREST, "avg_interest_rate_amt": "0"}  # ขอบล่าง ge=0
INVALID_INTEREST_CASES = [
    {**VALID_INTEREST, "record_date": TOMORROW},
    {**VALID_INTEREST, "security_type_desc": "null"},    # null_str_to_none แปลงเป็น None -> พังเพราะบังคับ str
    {**VALID_INTEREST, "security_desc": ""},             # string ว่างในฟิลด์บังคับ
    {**VALID_INTEREST, "avg_interest_rate_amt": "NULL"}, # string "NULL" ในฟิลด์ตัวเลขบังคับ
    {**VALID_INTEREST, "avg_interest_rate_amt": "-0.01"},
]

# --- 3. Frankfurter FX (/v2/rates) Payloads ---
VALID_FX_ALIAS = {"date": "2024-10-01", "base": "USD", "quote": "THB", "rate": 32.45}
VALID_FX_BY_NAME = {"record_date": "2024-10-01", "base": "USD", "quote": "JPY", "rate": "143.82"}
INVALID_FX_CASES = [
    {**VALID_FX_ALIAS, "date": TOMORROW},
    {**VALID_FX_ALIAS, "base": "usd"},    
    {**VALID_FX_ALIAS, "quote": "USDT"},  
    {**VALID_FX_ALIAS, "quote": "12A"},   
    {**VALID_FX_ALIAS, "rate": 0},        
    {**VALID_FX_ALIAS, "rate": -32.45},
]

def test_valid_debt() -> None :
    record_date = TreasuryDebtRecord.model_validate(VALID_DEBT)
    # assert record_date.record_date == 
