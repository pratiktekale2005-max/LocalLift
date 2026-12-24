import re
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.catalog import ProductCategoryResponse, PublicProductResponse

_HEX_COLOR_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


class StorefrontSettingsUpdateRequest(BaseModel):
    headline: str | None = Field(default=None, max_length=180)
    primary_color: str | None = Field(default=None, max_length=20)
    custom_domain: str | None = Field(default=None, max_length=255)
    show_prices: bool | None = None
    show_address: bool | None = None
    show_hours: bool | None = None
    enable_enquiries: bool | None = None
    seo_title: str | None = Field(default=None, max_length=160)
    seo_description: str | None = Field(default=None, max_length=300)
    operating_hours: dict | None = None
    social_links: dict | None = None

    @field_validator("primary_color")
    @classmethod
    def check_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        if not _HEX_COLOR_RE.match(value.strip()):
            raise ValueError("Primary color must be a valid hex code like #2455D6.")
        return value.strip().upper()


class StorefrontSettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    headline: str | None
    banner_url: str | None
    primary_color: str
    custom_domain: str | None
    domain_verified: bool
    show_prices: bool
    show_address: bool
    show_hours: bool
    enable_enquiries: bool
    seo_title: str | None
    seo_description: str | None
    operating_hours: dict | None = None
    social_links: dict | None = None


class PublicStorefrontEventRequest(BaseModel):
    event_type: Literal["storefront_view", "product_view", "whatsapp_click", "call_click"]
    product_id: uuid.UUID | None = None


class PublicStorefrontResponse(BaseModel):
    business_id: uuid.UUID
    slug: str
    name: str
    description: str | None
    logo_url: str | None
    category_name_en: str | None
    category_name_mr: str | None
    category_name_hi: str | None
    phone: str | None
    whatsapp_number: str | None
    whatsapp_url: str | None
    address: str | None
    city: str | None
    state: str | None
    pincode: str | None
    operating_hours: dict | None
    social_links: dict | None
    is_indexed: bool
    headline: str | None
    primary_color: str
    show_prices: bool
    show_address: bool
    show_hours: bool
    enable_enquiries: bool
    seo_title: str | None
    seo_description: str | None
    categories: list[ProductCategoryResponse]
    featured_products: list[PublicProductResponse]
    products: list[PublicProductResponse]
