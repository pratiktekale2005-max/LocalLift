from datetime import datetime
from decimal import Decimal
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrderItemInput(BaseModel):
    product_id: uuid.UUID
    quantity: int = Field(gt=0, le=10000)


class OrderCreateRequest(BaseModel):
    customer_id: uuid.UUID | None = None
    enquiry_id: uuid.UUID | None = None
    customer_name: str = Field(min_length=2, max_length=160)
    customer_phone: str = Field(min_length=10, max_length=24)
    customer_address: str | None = Field(default=None, max_length=500)
    discount_amount: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)
    notes: str | None = Field(default=None, max_length=2000)
    items: list[OrderItemInput] = Field(min_length=1, max_length=100)

    @field_validator("customer_phone")
    @classmethod
    def check_phone(cls, value: str) -> str:
        digits = "".join(ch for ch in value if ch.isdigit())
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError("Enter a valid customer phone number.")
        return value.strip()


class OrderStatusUpdateRequest(BaseModel):
    status: Literal["pending", "confirmed", "processing", "ready", "completed", "cancelled"]
    notes: str | None = Field(default=None, max_length=2000)


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID | None
    product_name_snapshot: str
    unit_price_snapshot: Decimal
    quantity: int
    line_total: Decimal


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    customer_id: uuid.UUID | None
    enquiry_id: uuid.UUID | None
    order_number: str
    status: str
    customer_name: str
    customer_phone: str
    customer_address: str | None
    subtotal: Decimal
    discount_amount: Decimal
    total_amount: Decimal
    payment_mode: str
    notes: str | None
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse] = []
