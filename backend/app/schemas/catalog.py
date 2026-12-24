from datetime import datetime
from decimal import Decimal
from typing import Literal
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductCategoryCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    sort_order: int = Field(default=0, ge=0, le=9999)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Category name must be at least 2 characters.")
        return cleaned


class ProductCategoryUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=120)
    sort_order: int | None = Field(default=None, ge=0, le=9999)


class ProductCategoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    name: str
    slug: str
    sort_order: int
    created_at: datetime


class ProductImageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    product_id: uuid.UUID
    image_url: str
    alt_text: str | None
    sort_order: int
    is_primary: bool
    created_at: datetime


class ProductCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    description: str | None = Field(default=None, max_length=3000)
    category_id: uuid.UUID | None = None
    price: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    original_price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    sku: str | None = Field(default=None, max_length=80)
    stock_quantity: int = Field(default=0, ge=0, le=1000000)
    low_stock_threshold: int = Field(default=5, ge=0, le=100000)
    status: Literal["active", "draft", "out_of_stock"] = "active"
    is_featured: bool = False

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 2:
            raise ValueError("Product name must be at least 2 characters.")
        return cleaned

    @field_validator("sku")
    @classmethod
    def clean_sku(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned or None


class ProductUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=180)
    description: str | None = Field(default=None, max_length=3000)
    category_id: uuid.UUID | None = None
    price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    original_price: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    sku: str | None = Field(default=None, max_length=80)
    stock_quantity: int | None = Field(default=None, ge=0, le=1000000)
    low_stock_threshold: int | None = Field(default=None, ge=0, le=100000)
    status: Literal["active", "draft", "out_of_stock"] | None = None
    is_featured: bool | None = None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    business_id: uuid.UUID
    category_id: uuid.UUID | None
    name: str
    description: str | None
    price: Decimal
    original_price: Decimal | None
    sku: str | None
    stock_quantity: int
    low_stock_threshold: int
    status: str
    is_featured: bool
    primary_image_url: str | None
    created_at: datetime
    updated_at: datetime
    category: ProductCategoryResponse | None = None
    images: list[ProductImageResponse] = []


class PublicProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    description: str | None
    price: Decimal | None
    original_price: Decimal | None
    stock_quantity: int
    status: str
    is_featured: bool
    primary_image_url: str | None
    category_id: uuid.UUID | None
    category_name: str | None = None
    images: list[ProductImageResponse] = []
    whatsapp_url: str | None = None
