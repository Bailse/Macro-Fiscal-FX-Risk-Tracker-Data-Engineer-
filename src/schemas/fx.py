from datetime import date
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field , field_validator

class FXRateRecord(BaseModel) :
    model_config = ConfigDict(populate_by_name = True)
    
    record_date : date = Field(alias="date")
    base: str = Field(pattern=r"^[A-Z]{3}$" , alias="base")
    quote: str = Field(pattern=r"^[A-Z]{3}$", alias="quote")
    rate : Decimal = Field(gt=0)

    @field_validator("record_date")
    @classmethod
    def validate_record_date(cls , v : date) -> date :
        if v > date.today():
            raise ValueError("Record date cannot be in the future")
        return v

    


