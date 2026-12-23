import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Money = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class MandateCreate(BaseModel):
    agent_id: uuid.UUID
    token_id: uuid.UUID
    max_amount_per_txn: Money
    max_total: Money
    allowed_merchants: list[str] = Field(min_length=1)
    expires_at: datetime

    @field_validator("allowed_merchants")
    @classmethod
    def normalize_merchants(cls, value: list[str]) -> list[str]:
        cleaned = [m.strip().lower() for m in value if m.strip()]
        if not cleaned:
            raise ValueError("allowed_merchants must contain at least one merchant")
        return cleaned

    @field_validator("expires_at")
    @classmethod
    def must_be_future_and_timezone_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("expires_at must include a timezone, e.g. 2027-12-31T00:00:00Z")
        if value <= datetime.now(timezone.utc):
            raise ValueError("expires_at must be in the future")
        return value

    @model_validator(mode="after")
    def total_covers_single_payment(self):
        if self.max_total < self.max_amount_per_txn:
            raise ValueError("max_total must be >= max_amount_per_txn")
        return self


class MandateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    agent_id: uuid.UUID
    token_id: uuid.UUID
    max_amount_per_txn: Decimal
    max_total: Decimal
    spent_total: Decimal
    allowed_merchants: list[str]
    expires_at: datetime
    status: str
    created_at: datetime


class PaymentCreate(BaseModel):
    mandate_id: uuid.UUID
    merchant: str = Field(min_length=1, max_length=255)
    amount: Money

    @field_validator("merchant")
    @classmethod
    def normalize_merchant(cls, value: str) -> str:
        return value.strip().lower()


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    idempotency_key: str
    mandate_id: uuid.UUID
    merchant: str
    amount: Decimal
    decision: str
    reason: str | None
    created_at: datetime
