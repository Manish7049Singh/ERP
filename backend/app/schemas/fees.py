from decimal import Decimal
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class FeesCreate(BaseModel):
    student_id: int = Field(gt=0)
    total_amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    paid_amount: Decimal = Field(default=Decimal("0"), ge=0, max_digits=12, decimal_places=2)
    balance_amount: Decimal | None = None
    status: str | None = None

    @model_validator(mode="after")
    def calculate_balance(self):
        if self.paid_amount > self.total_amount:
            raise ValueError("Paid amount cannot exceed the total")
        self.balance_amount = self.total_amount - self.paid_amount
        self.status = "paid" if not self.balance_amount else "partial" if self.paid_amount else "pending"
        return self


class FeePaymentCreate(BaseModel):
    request_id: UUID
    model_config = ConfigDict(str_strip_whitespace=True)
    amount: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    method: Literal["cash", "bank_transfer", "card", "other"]
    reference: str | None = Field(default=None, max_length=120)
