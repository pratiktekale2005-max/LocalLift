from contextlib import asynccontextmanager
import logging
import time
import uuid

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import get_settings

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    docs_url = "/docs" if settings.APP_ENV != "production" else None
    redoc_url = "/redoc" if settings.APP_ENV != "production" else None

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        issues = settings.validate_deployment_settings()
        if issues:
            joined = "; ".join(issues)
            logger.error("Deployment configuration validation failed: %s", joined)
            raise RuntimeError(f"Invalid {settings.APP_ENV} configuration: {joined}")
        yield

    application = FastAPI(
        title=settings.APP_NAME,
        description="REST API for LocalLift — From Local Business to Digital Brand.",
        version="0.8.0",
        docs_url=docs_url,
        redoc_url=redoc_url,
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Requested-With",
            "X-CSRF-Token",
            "X-Business-Id",
            "X-Request-Id",
        ],
        expose_headers=["X-Request-Id"],
    )

    @application.middleware("http")
    async def request_id_and_security_headers(request: Request, call_next):
        req_id = request.headers.get("X-Request-Id") or uuid.uuid4().hex
        request.state.request_id = req_id
        start = time.monotonic()
        response = await call_next(request)
        duration_ms = int((time.monotonic() - start) * 1000)
        response.headers["X-Request-Id"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if settings.APP_ENV == "production":
            response.headers["Strict-Transport-Security"] = "max-age=63072000; includeSubDomains"
        logger.info(
            "http_request method=%s path=%s status=%s duration_ms=%s request_id=%s",
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
            req_id,
        )
        return response

    @application.exception_handler(HTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException) -> JSONResponse:
        if isinstance(exc.detail, dict):
            code = str(exc.detail.get("code", "REQUEST_ERROR"))
            message = str(exc.detail.get("message", "Request failed."))
            details = exc.detail.get("details", [])
        else:
            code = "REQUEST_ERROR"
            message = str(exc.detail)
            details = []
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": {
                    "code": code,
                    "message": message,
                    "details": details,
                    "request_id": getattr(request.state, "request_id", None) or request.headers.get("X-Request-Id"),
                }
            },
            headers=exc.headers,
        )

    @application.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        cleaned_details = []
        for err in exc.errors():
            loc = ".".join(str(part) for part in err.get("loc", []) if part != "body")
            cleaned_details.append({"field": loc, "message": err.get("msg", "Invalid value")})
        first_msg = cleaned_details[0]["message"] if cleaned_details else "Validation error."
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "VALIDATION_ERROR",
                    "message": first_msg,
                    "details": cleaned_details,
                    "request_id": getattr(request.state, "request_id", None) or request.headers.get("X-Request-Id"),
                }
            },
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled error: %s", exc.__class__.__name__)
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred. Please try again later.",
                    "details": [],
                    "request_id": getattr(request.state, "request_id", None) or request.headers.get("X-Request-Id"),
                }
            },
        )

    @application.get("/", tags=["Root"])
    def root() -> dict:
        return {
            "data": {
                "service": settings.APP_NAME,
                "tagline": "From Local Business to Digital Brand.",
                "health": f"{settings.API_V1_PREFIX}/health",
                "docs": docs_url,
            }
        }

    application.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return application


app = create_app()
