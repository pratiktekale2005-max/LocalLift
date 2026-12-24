from datetime import datetime
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


def _clean_phone(value: str) -> str:
    cleaned = value.strip()
    digits = "".join(ch for ch in cleaned if ch.isdigit())
    if len(digits) < 10 or len(digits) > 15:
        raise ValueError("Enter a valid phone number (10 to 15 digits).")
    return cleaned


class CustomerConsentCreateRequest(BaseModel):
    purpose: Literal["enquiry_response", "order_updates", "marketing"]
    granted: bool
    note: str | None = Field(default=None, max_length=255)


class CustomerConsentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    purpose: str
    granted: bool
    source: str
    note: str | None
    recorded_at: datetime
    withdrawn_at: datetime | None


class CustomerCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=10, max_length=24)
    email: str | None = Field(default=None, max_length=255)
    address: str | None = Field(default=None, max_length=500)
    city: str | None = Field(default=None, max_length=100)
    source: Literal["manual", "enquiry", "order", "whatsapp"] = "manual"
    status: Literal["lead", "active", "inactive"] = "lead"
    notes: str | None = Field(default=None, max_length=2000)
    consent_marketing: bool = False

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str) -> str:
        return _clean_phone(value)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Invalid email address.")
        return cleaned


class CustomerUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=160)
    phone: str | None = Field(default=None, min_length=10, max_length=24)
    email: str | None = Field(default=None, max_length=255)
    address: str | None = Field(default=None, max_length=500)
    city: str | None = Field(default=None, max_length=100)
    status: Literal["lead", "active", "inactive"] | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_phone(value)


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    name: str
    phone: str
    email: str | None
    address: str | None
    city: str | None
    source: str
    status: str
    notes: str | None
    last_interaction_at: datetime | None
    is_anonymised: bool
    created_at: datetime
    updated_at: datetime
    consents: list[CustomerConsentResponse] = []
    marketing_consent_active: bool = False


class PublicEnquiryCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=160)
    phone: str = Field(min_length=10, max_length=24)
    email: str | None = Field(default=None, max_length=255)
    product_id: uuid.UUID | None = None
    subject: str | None = Field(default=None, max_length=180)
    message: str = Field(min_length=5, max_length=2000)
    consent_contact: bool = True
    consent_marketing: bool = False
    # Honeypot field (bots often populate hidden fields)
    website: str | None = Field(default=None, max_length=200)

    @field_validator("phone")
    @classmethod
    def check_phone(cls, value: str) -> str:
        return _clean_phone(value)

    @field_validator("email")
    @classmethod
    def check_email(cls, value: str | None) -> str | None:
        if value is None or not value.strip():
            return None
        cleaned = value.strip().lower()
        if "@" not in cleaned or "." not in cleaned.split("@")[-1]:
            raise ValueError("Invalid email address.")
        return cleaned


class EnquiryUpdateRequest(BaseModel):
    status: Literal["new", "contacted", "converted", "closed"] | None = None
    internal_notes: str | None = Field(default=None, max_length=2000)
    assigned_to_user_id: uuid.UUID | None = None


class EnquiryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    customer_id: uuid.UUID | None
    product_id: uuid.UUID | None
    assigned_to_user_id: uuid.UUID | None
    converted_order_id: uuid.UUID | None
    name: str
    phone: str
    email: str | None
    subject: str | None
    message: str
    status: str
    source: str
    internal_notes: str | None
    consent_contact: bool
    consent_marketing: bool
    created_at: datetime
    updated_at: datetime
