import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, verify_csrf
from app.core.database import get_db
from app.models.business import BusinessCategory, BusinessMember
from app.models.catalog import ProductCategory
from app.schemas.business import BusinessCategoryResponse
from app.schemas.catalog import (
    ProductCategoryCreateRequest,
    ProductCategoryResponse,
    ProductCategoryUpdateRequest,
)
from app.utils.slug import slugify

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("/business", summary="List active business categories (EN/MR/HI)")
def list_business_categories(db: Session = Depends(get_db)) -> dict:
    categories = db.scalars(
        select(BusinessCategory)
        .where(BusinessCategory.is_active.is_(True))
        .order_by(BusinessCategory.sort_order.asc(), BusinessCategory.name_en.asc())
    ).all()
    return {
        "data": [
            BusinessCategoryResponse.model_validate(cat).model_dump(mode="json")
            for cat in categories
        ]
    }


@router.get("/products", summary="List current business product categories")
def list_product_categories(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(ProductCategory)
        .where(ProductCategory.business_id == membership.business_id)
        .order_by(ProductCategory.sort_order.asc(), ProductCategory.name.asc())
    ).all()
    return {
        "data": [ProductCategoryResponse.model_validate(r).model_dump(mode="json") for r in rows]
    }


@router.post("/products", status_code=status.HTTP_201_CREATED, summary="Create a product category")
def create_product_category(
    payload: ProductCategoryCreateRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    slug = slugify(payload.name, fallback="category")
    existing = db.scalars(
        select(ProductCategory).where(
            ProductCategory.business_id == membership.business_id,
            ProductCategory.slug == slug,
        )
    ).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"code": "CATEGORY_EXISTS", "message": "A product category with this name already exists."},
        )
    row = ProductCategory(
        business_id=membership.business_id,
        name=payload.name,
        slug=slug,
        sort_order=payload.sort_order,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"data": ProductCategoryResponse.model_validate(row).model_dump(mode="json")}


@router.patch("/products/{category_id}", summary="Update a product category")
def update_product_category(
    category_id: uuid.UUID,
    payload: ProductCategoryUpdateRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = db.scalars(
        select(ProductCategory).where(
            ProductCategory.id == category_id,
            ProductCategory.business_id == membership.business_id,
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CATEGORY_NOT_FOUND", "message": "Product category not found."},
        )
    updates = payload.model_dump(exclude_unset=True)
    if "name" in updates and updates["name"] is not None:
        new_name = updates["name"].strip()
        new_slug = slugify(new_name, fallback="category")
        dup = db.scalars(
            select(ProductCategory).where(
                ProductCategory.business_id == membership.business_id,
                ProductCategory.slug == new_slug,
                ProductCategory.id != row.id,
            )
        ).first()
        if dup is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "CATEGORY_EXISTS", "message": "Another category with this name already exists."},
            )
        row.name = new_name
        row.slug = new_slug
    if "sort_order" in updates and updates["sort_order"] is not None:
        row.sort_order = updates["sort_order"]
    db.commit()
    db.refresh(row)
    return {"data": ProductCategoryResponse.model_validate(row).model_dump(mode="json")}


@router.delete("/products/{category_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a product category")
def delete_product_category(
    category_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> None:
    row = db.scalars(
        select(ProductCategory).where(
            ProductCategory.id == category_id,
            ProductCategory.business_id == membership.business_id,
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "CATEGORY_NOT_FOUND", "message": "Product category not found."},
        )
    db.delete(row)
    db.commit()
