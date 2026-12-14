from datetime import date, timedelta
from decimal import Decimal

import pytest
from pydantic import ValidationError
from src.schemas.fx import FXRateRecord
from src.schemas.treasury import (
    TreasuryDebtRecord,
    TreasuryInterestRecord,
    TreasuryResponse,
)

TOMORROW = str(date.today() + timedelta(days=1))

# --- 1. Treasury Debt Payloads ---
VALID_DEBT = {
    "record_date": "2024-10-01",
    "tot_pub_debt_out_amt": "35464673929171.69",
    "debt_held_public_amt": "28307295932613.21",
    "intragov_hold_amt": "7157377996558.48",
}
VALID_DEBT_NULL_OPTIONALS = {   
    **VALID_DEBT,  
    "debt_held_public_amt": "null",
    "intragov_hold_amt": "   ",
}
VALID_DEBT_RESPONSE = {
    "data": [VALID_DEBT, VALID_DEBT_NULL_OPTIONALS],
    "meta": {"total-count": 2, "total-pages": 1},
}
INVALID_DEBT_CASES = [
    {**VALID_DEBT, "record_date": TOMORROW},          
    {**VALID_DEBT, "tot_pub_debt_out_amt": "0"},      
    {**VALID_DEBT, "tot_pub_debt_out_amt": "-100.5"}, 
    {**VALID_DEBT, "tot_pub_debt_out_amt": "null"},   
    {**VALID_DEBT, "debt_held_public_amt": "-1"},     
]

# --- 2. Treasury Interest Payloads ---
VALID_INTEREST = {
    "record_date": "2024-09-30",
    "security_type_desc": "Marketable",
    "security_desc": "Treasury Bills",
    "avg_interest_rate_amt": "5.214",
}
VALID_INTEREST_ZERO = {**VALID_INTEREST, "avg_interest_rate_amt": "0"}
INVALID_INTEREST_CASES = [
    {**VALID_INTEREST, "record_date": TOMORROW},
    {**VALID_INTEREST, "security_type_desc": "null"},    
    {**VALID_INTEREST, "security_desc": ""},             
    {**VALID_INTEREST, "avg_interest_rate_amt": "NULL"}, 
    {**VALID_INTEREST, "avg_interest_rate_amt": "-0.01"},
]

# --- 3. Frankfurter FX (/v2/rates) Payloads ---
VALID_FX_ALIAS = {"date": "2024-10-01", 
                    "base": "USD", 
                    "quote": "THB", 
                    "rate": 32.45}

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
    record = TreasuryDebtRecord.model_validate(VALID_DEBT)
    assert record.record_date == date(2024,10,1)
    assert record.tot_pub_debt_out_amt == Decimal("35464673929171.69")
    assert record.debt_held_public_amt == Decimal("28307295932613.21")
    assert record.intragov_hold_amt == Decimal("7157377996558.48")

    record = TreasuryDebtRecord.model_validate(VALID_DEBT_NULL_OPTIONALS)
    assert record.record_date == date(2024,10,1)
    assert record.tot_pub_debt_out_amt == Decimal("35464673929171.69")
    assert record.debt_held_public_amt is None
    assert record.intragov_hold_amt is None
    
    record = TreasuryResponse[TreasuryDebtRecord].model_validate(VALID_DEBT_RESPONSE)
    assert len(record.data) == 2
    assert record.meta.total_count == 2    
    assert record.meta.total_pages == 1


@pytest.mark.parametrize("bad_payload",INVALID_DEBT_CASES )
def test_invalid_debt(bad_payload:dict ) -> None :
    with pytest.raises(ValidationError):
        TreasuryDebtRecord.model_validate(bad_payload)


def test_valid_interest() -> None :
    record = TreasuryInterestRecord.model_validate(VALID_INTEREST)
    assert record.record_date == date(2024,9,30)
    assert record.security_type_desc == "Marketable"
    assert record.security_desc == "Treasury Bills"
    assert record.avg_interest_rate_amt == Decimal("5.214")
        
    record = TreasuryInterestRecord.model_validate(VALID_INTEREST_ZERO)
    assert  record.avg_interest_rate_amt == Decimal(0)

@pytest.mark.parametrize("bad_payload",INVALID_INTEREST_CASES )
def test_invalid_interest(bad_payload:dict ) -> None :
    with pytest.raises(ValidationError):
        TreasuryInterestRecord.model_validate(bad_payload)

def test_valid_fx() -> None :
    record = FXRateRecord.model_validate(VALID_FX_ALIAS)
    assert record.record_date == date(2024,10,1)
    assert record.base == "USD"
    assert record.quote == "THB"
    assert record.rate == Decimal('32.45')

    record = FXRateRecord.model_validate(VALID_FX_BY_NAME)
    assert record.record_date == date(2024,10,1)
    assert record.base == "USD"
    assert record.quote == "JPY"
    assert record.rate == Decimal("143.82")

@pytest.mark.parametrize("bad_payload",INVALID_FX_CASES )
def test_invalid_fx(bad_payload:dict ) -> None :
    with pytest.raises(ValidationError):
        FXRateRecord.model_validate(bad_payload)

