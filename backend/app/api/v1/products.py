
from pathlib import Path
import uuid

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from sqlalchemy import asc, desc, func, select
from sqlalchemy.orm import Session, joinedload

from app.api.deps import get_current_membership, verify_csrf
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.models.business import BusinessMember
from app.models.catalog import Product, ProductCategory, ProductImage
from app.schemas.catalog import (
    ProductCreateRequest,
    ProductImageResponse,
    ProductResponse,
    ProductUpdateRequest,
)
from app.services.audit import record_audit_event
from app.services.entitlements import enforce_product_limit
from app.services.storage import delete_local_product_image, save_product_image

router = APIRouter(prefix="/products", tags=["Products"])


def _load_product(db: Session, business_id: uuid.UUID, product_id: uuid.UUID) -> Product | None:
    return db.scalars(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.images))
        .where(Product.id == product_id, Product.business_id == business_id)
    ).unique().first()


def _validate_category(db: Session, business_id: uuid.UUID, category_id: uuid.UUID | None) -> None:
    if category_id is None:
        return
    cat = db.scalars(
        select(ProductCategory.id).where(
            ProductCategory.id == category_id,
            ProductCategory.business_id == business_id,
        )
    ).first()
    if cat is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_CATEGORY", "message": "Selected product category does not exist."},
        )


@router.get("", summary="List current business products with search, filter, sort, and pagination")
def list_products(
    search: str | None = Query(default=None, max_length=120),
    category_id: uuid.UUID | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    featured: bool | None = Query(default=None),
    sort_by: str = Query(default="created_at"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    conditions = [Product.business_id == membership.business_id]
    if search and search.strip():
        like = f"%{search.strip()}%"
        conditions.append(Product.name.ilike(like) | Product.sku.ilike(like))
    if category_id:
        conditions.append(Product.category_id == category_id)
    if status_filter in {"active", "draft", "out_of_stock"}:
        conditions.append(Product.status == status_filter)
    if featured is not None:
        conditions.append(Product.is_featured.is_(featured))

    sort_map = {
        "created_at": Product.created_at,
        "price": Product.price,
        "name": Product.name,
        "stock_quantity": Product.stock_quantity,
    }
    order_col = sort_map.get(sort_by, Product.created_at)
    order_expr = asc(order_col) if sort_dir.lower() == "asc" else desc(order_col)

    total = db.scalar(select(func.count(Product.id)).where(*conditions)) or 0
    rows = db.scalars(
        select(Product)
        .options(joinedload(Product.category), joinedload(Product.images))
        .where(*conditions)
        .order_by(order_expr)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).unique().all()

    return {
        "data": [ProductResponse.model_validate(r).model_dump(mode="json") for r in rows],
        "meta": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": (total + page_size - 1) // page_size if total else 0,
        },
    }


@router.post("", status_code=status.HTTP_201_CREATED, summary="Create a new product")
def create_product(
    payload: ProductCreateRequest,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    _validate_category(db, membership.business_id, payload.category_id)
    enforce_product_limit(db, membership.business_id)
    if payload.sku:
        dup_sku = db.scalars(
            select(Product.id).where(
                Product.business_id == membership.business_id,
                Product.sku == payload.sku,
            )
        ).first()
        if dup_sku is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "DUPLICATE_SKU", "message": "A product with this SKU already exists."},
            )

    product = Product(
        business_id=membership.business_id,
        category_id=payload.category_id,
        name=payload.name,
        description=payload.description.strip() if payload.description else None,
        price=payload.price,
        original_price=payload.original_price,
        sku=payload.sku,
        stock_quantity=payload.stock_quantity,
        low_stock_threshold=payload.low_stock_threshold,
        status=payload.status,
        is_featured=payload.is_featured,
    )
    db.add(product)
    db.flush()
    record_audit_event(
        db,
        action="product.created",
        entity_type="product",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=product.id,
        metadata={"name": product.name},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    created = _load_product(db, membership.business_id, product.id)
    assert created is not None
    return {"data": ProductResponse.model_validate(created).model_dump(mode="json")}


@router.get("/{product_id}", summary="Get single product (tenant-isolated)")
def get_product(
    product_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    product = _load_product(db, membership.business_id, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PRODUCT_NOT_FOUND", "message": "Product not found."},
        )
    return {"data": ProductResponse.model_validate(product).model_dump(mode="json")}


@router.patch("/{product_id}", summary="Update a product")
def update_product(
    product_id: uuid.UUID,
    payload: ProductUpdateRequest,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    product = _load_product(db, membership.business_id, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PRODUCT_NOT_FOUND", "message": "Product not found."},
        )
    updates = payload.model_dump(exclude_unset=True)
    if "category_id" in updates:
        _validate_category(db, membership.business_id, updates["category_id"])
    if "sku" in updates and updates["sku"]:
        sku_clean = updates["sku"].strip()
        dup_sku = db.scalars(
            select(Product.id).where(
                Product.business_id == membership.business_id,
                Product.sku == sku_clean,
                Product.id != product.id,
            )
        ).first()
        if dup_sku is not None:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"code": "DUPLICATE_SKU", "message": "Another product already uses this SKU."},
            )
        updates["sku"] = sku_clean

    for field, value in updates.items():
        if isinstance(value, str):
            value = value.strip() or None
        setattr(product, field, value)

    record_audit_event(
        db,
        action="product.updated",
        entity_type="product",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=product.id,
        metadata={"fields": sorted(updates.keys())},
        ip_address=request.client.host if request.client else None,
    )
    db.commit()
    updated = _load_product(db, membership.business_id, product.id)
    assert updated is not None
    return {"data": ProductResponse.model_validate(updated).model_dump(mode="json")}


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a product")
def delete_product(
    product_id: uuid.UUID,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> None:
    product = _load_product(db, membership.business_id, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PRODUCT_NOT_FOUND", "message": "Product not found."},
        )
    image_urls = [img.image_url for img in product.images]
    record_audit_event(
        db,
        action="product.deleted",
        entity_type="product",
        actor_user_id=membership.user_id,
        business_id=membership.business_id,
        entity_id=product.id,
        metadata={"name": product.name},
        ip_address=request.client.host if request.client else None,
    )
    db.delete(product)
    db.commit()
    for url in image_urls:
        delete_local_product_image(
            business_id=membership.business_id,
            product_id=product_id,
            image_url=url,
            settings=settings,
        )


@router.post("/{product_id}/images", status_code=status.HTTP_201_CREATED, summary="Upload a product image")
async def upload_product_image(
    product_id: uuid.UUID,
    file: UploadFile = File(...),
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    product = _load_product(db, membership.business_id, product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "PRODUCT_NOT_FOUND", "message": "Product not found."},
        )
    if len(product.images) >= 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "IMAGE_LIMIT_REACHED", "message": "Maximum 8 images allowed per product."},
        )

    image_url = await save_product_image(
        file=file,
        business_id=membership.business_id,
        product_id=product.id,
        settings=settings,
    )
    is_first = len(product.images) == 0
    img = ProductImage(
        business_id=membership.business_id,
        product_id=product.id,
        image_url=image_url,
        alt_text=product.name[:200],
        sort_order=len(product.images),
        is_primary=is_first,
    )
    db.add(img)
    if is_first or not product.primary_image_url:
        product.primary_image_url = image_url
    db.commit()
    db.refresh(img)
    return {"data": ProductImageResponse.model_validate(img).model_dump(mode="json")}


@router.delete("/{product_id}/images/{image_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Remove a product image")
def remove_product_image(
    product_id: uuid.UUID,
    image_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> None:
    img = db.scalars(
        select(ProductImage).where(
            ProductImage.id == image_id,
            ProductImage.product_id == product_id,
            ProductImage.business_id == membership.business_id,
        )
    ).first()
    if img is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "IMAGE_NOT_FOUND", "message": "Image not found."},
        )
    removed_url = img.image_url
    was_primary = img.is_primary
    db.delete(img)
    db.flush()

    product = _load_product(db, membership.business_id, product_id)
    if product is not None and (was_primary or product.primary_image_url == removed_url):
        next_img = product.images[0] if product.images else None
        if next_img is not None:
            next_img.is_primary = True
            product.primary_image_url = next_img.image_url
        else:
            product.primary_image_url = None
    db.commit()
    delete_local_product_image(
        business_id=membership.business_id,
        product_id=product_id,
        image_url=removed_url,
        settings=settings,
    )


@router.get("/media/{business_id}/{product_id}/{filename}", summary="Serve a validated product image")
def serve_product_image(
    business_id: uuid.UUID,
    product_id: uuid.UUID,
    filename: str,
    settings: Settings = Depends(get_settings),
) -> FileResponse:
    safe_name = Path(filename).name
    if safe_name != filename or ".." in filename:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid filename.")
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    file_path = (upload_root / "products" / str(business_id) / str(product_id) / safe_name).resolve()
    if not str(file_path).startswith(str(upload_root)) or not file_path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image not found.")
    return FileResponse(file_path)
