from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TreasuryBaseRecord(BaseModel):
    record_date: date

    @field_validator("record_date")
    @classmethod
    def check_not_future_date(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Record date cannot be in the future")
        return v


class TreasuryDebtRecord(TreasuryBaseRecord):  # filter data
    tot_pub_debt_out_amt: Decimal = Field(gt=0)
    debt_held_public_amt: Decimal | None = Field(default=None, ge=0)
    intragov_hold_amt: Decimal | None = Field(default=None, ge=0)

    @field_validator(
        "debt_held_public_amt",
        "intragov_hold_amt",
        "tot_pub_debt_out_amt",
        mode="before",
    )
    # we want to change data to None if it is "null" or "" and Pydantic will raise error if data is not Decimal or None
    @classmethod
    def null_str_to_none(cls, v: object) -> object:
        if isinstance(v, str) and v.strip().lower() in {"null", ""}:
            return None
        return v


class TreasuryInterestRecord(TreasuryBaseRecord):
    security_type_desc: str
    security_desc: str
    avg_interest_rate_amt: Decimal = Field(ge=0)

    @field_validator(
        "security_desc", "security_type_desc", "avg_interest_rate_amt", mode="before"
    )
    # run function before change type of data
    @classmethod
    def null_str_to_none(cls, v: object) -> object:
        if isinstance(v, str) and v.strip().lower() in {"null", ""}:
            return None
        return v


class TreasuryMeta(BaseModel):
    model_config = ConfigDict(populate_by_name=True)
    total_count: int = Field(ge=0, alias="total-count")
    total_pages: int = Field(ge=0, alias="total-pages")


class TreasuryResponse[T](BaseModel):  # [T] data type depends on the type we call
    data: list[T]
    meta: TreasuryMeta
