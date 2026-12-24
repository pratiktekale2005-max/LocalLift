from pathlib import Path
import uuid

from fastapi import HTTPException, UploadFile, status

from app.core.config import Settings

ALLOWED_IMAGE_SIGNATURES: dict[str, tuple[str, ...]] = {
    "image/png": (".png",),
    "image/jpeg": (".jpg", ".jpeg"),
    "image/webp": (".webp",),
}


def _detect_image_mime(header: bytes) -> str | None:
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if header.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return "image/webp"
    return None


async def _validate_and_save_image(
    *,
    file: UploadFile,
    subdir: Path,
    max_bytes: int,
    url_prefix: str,
    settings: Settings,
) -> str:
    content = await file.read(max_bytes + 1)
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "EMPTY_FILE", "message": "Uploaded file is empty."},
        )
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail={
                "code": "FILE_TOO_LARGE",
                "message": f"Image must be smaller than {max_bytes // (1024 * 1024)} MB.",
            },
        )

    detected_mime = _detect_image_mime(content[:16])
    if detected_mime not in ALLOWED_IMAGE_SIGNATURES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={
                "code": "INVALID_FILE_TYPE",
                "message": "Only valid PNG, JPEG, or WebP images are allowed.",
            },
        )

    original_ext = Path(file.filename or "").suffix.lower()
    allowed_exts = ALLOWED_IMAGE_SIGNATURES[detected_mime]
    safe_ext = original_ext if original_ext in allowed_exts else allowed_exts[0]

    if settings.STORAGE_PROVIDER == "cloudinary":
        if not (settings.CLOUDINARY_CLOUD_NAME and settings.CLOUDINARY_API_KEY and settings.CLOUDINARY_API_SECRET):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail={
                    "code": "STORAGE_NOT_CONFIGURED",
                    "message": "Cloudinary credentials are not configured.",
                },
            )
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "STORAGE_ADAPTER_PENDING",
                "message": "Cloudinary upload adapter activation is scheduled when credentials are connected.",
            },
        )

    upload_root = Path(settings.UPLOAD_DIR).resolve()
    target_dir = (upload_root / subdir).resolve()
    if not str(target_dir).startswith(str(upload_root)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"code": "INVALID_PATH", "message": "Invalid storage path."},
        )
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{safe_ext}"
    (target_dir / filename).write_bytes(content)

    return f"{url_prefix}/{filename}"


async def save_business_logo(
    *,
    file: UploadFile,
    business_id: uuid.UUID,
    settings: Settings,
) -> str:
    return await _validate_and_save_image(
        file=file,
        subdir=Path("logos") / str(business_id),
        max_bytes=settings.MAX_LOGO_UPLOAD_BYTES,
        url_prefix=f"{settings.API_V1_PREFIX}/businesses/logos/{business_id}",
        settings=settings,
    )


async def save_product_image(
    *,
    file: UploadFile,
    business_id: uuid.UUID,
    product_id: uuid.UUID,
    settings: Settings,
) -> str:
    return await _validate_and_save_image(
        file=file,
        subdir=Path("products") / str(business_id) / str(product_id),
        max_bytes=3 * 1024 * 1024,
        url_prefix=f"{settings.API_V1_PREFIX}/products/media/{business_id}/{product_id}",
        settings=settings,
    )


def delete_local_product_image(
    *,
    business_id: uuid.UUID,
    product_id: uuid.UUID,
    image_url: str,
    settings: Settings,
) -> None:
    if settings.STORAGE_PROVIDER != "local":
        return
    filename = Path(image_url).name
    if not filename or ".." in filename:
        return
    upload_root = Path(settings.UPLOAD_DIR).resolve()
    file_path = (upload_root / "products" / str(business_id) / str(product_id) / filename).resolve()
    if str(file_path).startswith(str(upload_root)) and file_path.is_file():
        file_path.unlink(missing_ok=True)
