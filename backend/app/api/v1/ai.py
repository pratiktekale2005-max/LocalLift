from datetime import date, datetime, timezone
import json
from typing import Literal
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, Field
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_membership, require_super_admin, verify_csrf
from app.api.v1.analytics import compute_business_analytics
from app.core.config import Settings, get_settings
from app.core.database import get_db
from app.core.rate_limit import auth_rate_limiter
from app.models.ai import (
    AIGeneratedContent,
    AIUsageLog,
    FestivalCalendarEntry,
    MarketingCampaign,
)
from app.models.business import BusinessMember
from app.models.catalog import Product
from app.models.user import User
from app.prompts.templates import build_assistant_prompts, build_marketing_prompts
from app.services.ai import run_ai_completion

router = APIRouter(prefix="/ai", tags=["AI Assistant & Marketing"])


class AssistantQuestionRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    language: Literal["en", "mr", "hi"] = "en"


class MarketingGenerateRequest(BaseModel):
    content_type: Literal[
        "instagram_caption",
        "facebook_post",
        "whatsapp_message",
        "product_launch",
        "festival_promotion",
        "special_offer",
        "business_introduction",
        "product_description",
        "product_highlights",
        "tagline",
        "seo_description",
    ]
    platform: Literal["whatsapp", "instagram", "facebook", "storefront", "general"] = "whatsapp"
    tone: Literal["professional", "friendly", "traditional", "attractive", "promotional"] = "friendly"
    language: Literal["en", "mr", "hi"] = "en"
    product_id: uuid.UUID | None = None
    extra_instructions: str | None = Field(default=None, max_length=600)


class DraftUpdateRequest(BaseModel):
    title: str | None = Field(default=None, max_length=180)
    content_text: str = Field(min_length=1, max_length=5000)


class CampaignCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=180)
    occasion: str | None = Field(default=None, max_length=120)
    language: Literal["en", "mr", "hi"] = "en"
    platform: Literal["whatsapp", "instagram", "facebook", "general"] = "whatsapp"
    message_draft: str = Field(min_length=5, max_length=3000)
    scheduled_date: date | None = None


class FestivalUpdateRequest(BaseModel):
    configured_date: date | None = None
    is_date_verified: bool | None = None
    campaign_idea_en: str | None = Field(default=None, max_length=600)
    campaign_idea_mr: str | None = Field(default=None, max_length=600)
    campaign_idea_hi: str | None = Field(default=None, max_length=600)


def _enforce_ai_rate_limit(request: Request, business_id: uuid.UUID, settings: Settings) -> None:
    if not settings.AUTH_RATE_LIMIT_ENABLED:
        return
    auth_rate_limiter.check(
        key=f"ai:{business_id}",
        max_requests=settings.AI_RATE_LIMIT_PER_MINUTE,
        window_seconds=60,
    )


def _build_safe_business_context(db: Session, membership: BusinessMember) -> dict:
    """Build PII-free, tenant-scoped business context for AI prompts."""
    biz = membership.business
    products = db.scalars(
        select(Product).where(Product.business_id == biz.id).order_by(Product.created_at.desc()).limit(25)
    ).all()
    analytics = compute_business_analytics(db, biz.id, preset="last_30d")

    return {
        "business": {
            "name": biz.name,
            "city": biz.city,
            "state": biz.state,
            "category": biz.category.name_en if biz.category else None,
            "description": (biz.description or "")[:400],
        },
        "last_30_days_verified_metrics": analytics["metrics"],
        "top_products": analytics["top_products"][:5],
        "catalogue_summary": [
            {
                "name": p.name,
                "price_inr": str(p.price),
                "stock_quantity": p.stock_quantity,
                "low_stock_threshold": p.low_stock_threshold,
                "status": p.status,
            }
            for p in products
        ],
        "privacy_note": "Customer personal details are intentionally excluded from AI context.",
    }


@router.get("/status", summary="Check AI provider configuration and monthly quota")
def get_ai_status(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> dict:
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    used = (
        db.scalar(
            select(func.count(AIUsageLog.id)).where(
                AIUsageLog.business_id == membership.business_id,
                AIUsageLog.created_at >= month_start,
                AIUsageLog.status == "success",
            )
        )
        or 0
    )
    return {
        "data": {
            "provider": settings.AI_PROVIDER,
            "configured": settings.ai_configured,
            "model": (
                settings.GEMINI_MODEL
                if settings.AI_PROVIDER == "gemini"
                else settings.OPENAI_MODEL
                if settings.AI_PROVIDER == "openai"
                else None
            ),
            "monthly_used": used,
            "monthly_limit": settings.AI_MONTHLY_LIMIT,
        }
    }


@router.post("/assistant", summary="Ask the context-aware AI Business Assistant")
def ask_assistant(
    payload: AssistantQuestionRequest,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    _enforce_ai_rate_limit(request, membership.business_id, settings)
    context = _build_safe_business_context(db, membership)
    system_prompt, user_prompt = build_assistant_prompts(
        payload.question,
        json.dumps(context, ensure_ascii=False),
        payload.language,
    )
    result = run_ai_completion(
        db,
        settings=settings,
        business_id=membership.business_id,
        user_id=membership.user_id,
        feature="assistant",
        language=payload.language,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )
    return {
        "data": {
            "answer": result.text,
            "language": payload.language,
            "provider": result.provider,
            "model": result.model,
            "context_metrics_snapshot": context["last_30_days_verified_metrics"],
            "ai_generated": True,
        }
    }


@router.post("/marketing/generate", status_code=status.HTTP_201_CREATED, summary="Generate and save marketing content draft")
def generate_marketing_content(
    payload: MarketingGenerateRequest,
    request: Request,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    _enforce_ai_rate_limit(request, membership.business_id, settings)
    biz = membership.business
    product_info = None
    if payload.product_id is not None:
        product = db.scalars(
            select(Product).where(
                Product.id == payload.product_id,
                Product.business_id == biz.id,
            )
        ).first()
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail={"code": "PRODUCT_NOT_FOUND", "message": "Selected product not found."},
            )
        product_info = {
            "name": product.name,
            "description": product.description,
            "price_inr": str(product.price),
        }

    context = {
        "business_name": biz.name,
        "city": biz.city,
        "category": biz.category.name_en if biz.category else None,
        "business_description": (biz.description or "")[:300],
        "selected_product": product_info,
    }
    system_prompt, user_prompt = build_marketing_prompts(
        content_type=payload.content_type,
        platform=payload.platform,
        tone=payload.tone,
        language=payload.language,
        context_json=json.dumps(context, ensure_ascii=False),
        extra_instructions=payload.extra_instructions,
    )
    result = run_ai_completion(
        db,
        settings=settings,
        business_id=biz.id,
        user_id=membership.user_id,
        feature="marketing",
        language=payload.language,
        system_prompt=system_prompt,
        user_prompt=user_prompt,
    )

    draft = AIGeneratedContent(
        business_id=biz.id,
        user_id=membership.user_id,
        product_id=payload.product_id,
        content_type=payload.content_type,
        platform=payload.platform,
        tone=payload.tone,
        language=payload.language,
        title=f"{payload.content_type.replace('_', ' ').title()} ({payload.language.upper()})",
        prompt_summary=(payload.extra_instructions or "")[:280] or None,
        content_text=result.text,
        is_saved_draft=True,
        provider=result.provider,
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return {
        "data": {
            "id": str(draft.id),
            "title": draft.title,
            "content_type": draft.content_type,
            "platform": draft.platform,
            "tone": draft.tone,
            "language": draft.language,
            "content_text": draft.content_text,
            "provider": draft.provider,
            "created_at": draft.created_at.isoformat(),
        }
    }


@router.get("/drafts", summary="List saved AI marketing drafts")
def list_drafts(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(AIGeneratedContent)
        .where(AIGeneratedContent.business_id == membership.business_id)
        .order_by(desc(AIGeneratedContent.created_at))
        .limit(50)
    ).all()
    return {
        "data": [
            {
                "id": str(d.id),
                "title": d.title,
                "content_type": d.content_type,
                "platform": d.platform,
                "tone": d.tone,
                "language": d.language,
                "content_text": d.content_text,
                "provider": d.provider,
                "created_at": d.created_at.isoformat(),
            }
            for d in rows
        ]
    }


@router.patch("/drafts/{draft_id}", summary="Edit a saved marketing draft")
def update_draft(
    draft_id: uuid.UUID,
    payload: DraftUpdateRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = db.scalars(
        select(AIGeneratedContent).where(
            AIGeneratedContent.id == draft_id,
            AIGeneratedContent.business_id == membership.business_id,
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DRAFT_NOT_FOUND", "message": "Draft not found."},
        )
    if payload.title is not None:
        row.title = payload.title.strip() or row.title
    row.content_text = payload.content_text.strip()
    db.commit()
    return {"data": {"id": str(row.id), "title": row.title, "content_text": row.content_text}}


@router.delete("/drafts/{draft_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a saved draft")
def delete_draft(
    draft_id: uuid.UUID,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> None:
    row = db.scalars(
        select(AIGeneratedContent).where(
            AIGeneratedContent.id == draft_id,
            AIGeneratedContent.business_id == membership.business_id,
        )
    ).first()
    if row is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": "DRAFT_NOT_FOUND", "message": "Draft not found."},
        )
    db.delete(row)
    db.commit()


@router.get("/campaigns", summary="List saved marketing campaign drafts")
def list_campaigns(
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
) -> dict:
    rows = db.scalars(
        select(MarketingCampaign)
        .where(MarketingCampaign.business_id == membership.business_id)
        .order_by(desc(MarketingCampaign.created_at))
        .limit(50)
    ).all()
    return {
        "data": [
            {
                "id": str(c.id),
                "title": c.title,
                "occasion": c.occasion,
                "language": c.language,
                "platform": c.platform,
                "message_draft": c.message_draft,
                "scheduled_date": c.scheduled_date.isoformat() if c.scheduled_date else None,
                "status": c.status,
            }
            for c in rows
        ]
    }


@router.post("/campaigns", status_code=status.HTTP_201_CREATED, summary="Save a festival or seasonal marketing campaign draft")
def create_campaign(
    payload: CampaignCreateRequest,
    membership: BusinessMember = Depends(get_current_membership),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = MarketingCampaign(
        business_id=membership.business_id,
        title=payload.title.strip(),
        occasion=payload.occasion.strip() if payload.occasion else None,
        language=payload.language,
        platform=payload.platform,
        message_draft=payload.message_draft.strip(),
        scheduled_date=payload.scheduled_date,
        status="draft",
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return {
        "data": {
            "id": str(row.id),
            "title": row.title,
            "occasion": row.occasion,
            "status": row.status,
            "scheduled_date": row.scheduled_date.isoformat() if row.scheduled_date else None,
        }
    }


@router.get("/festivals", summary="List Indian festival marketing calendar entries")
def list_festivals(db: Session = Depends(get_db)) -> dict:
    rows = db.scalars(
        select(FestivalCalendarEntry).order_by(
            FestivalCalendarEntry.typical_month.asc(),
            FestivalCalendarEntry.name_en.asc(),
        )
    ).all()
    return {
        "data": [
            {
                "id": str(f.id),
                "slug": f.slug,
                "name_en": f.name_en,
                "name_mr": f.name_mr,
                "name_hi": f.name_hi,
                "typical_month": f.typical_month,
                "configured_date": f.configured_date.isoformat() if f.configured_date else None,
                "is_date_verified": f.is_date_verified,
                "is_lunar_calendar": f.is_lunar_calendar,
                "campaign_idea_en": f.campaign_idea_en,
                "campaign_idea_mr": f.campaign_idea_mr,
                "campaign_idea_hi": f.campaign_idea_hi,
            }
            for f in rows
        ]
    }


@router.patch("/festivals/{festival_id}", summary="Update festival date/ideas (Super Admin only)")
def update_festival(
    festival_id: uuid.UUID,
    payload: FestivalUpdateRequest,
    _admin: User = Depends(require_super_admin),
    db: Session = Depends(get_db),
    _csrf: None = Depends(verify_csrf),
) -> dict:
    row = db.get(FestivalCalendarEntry, festival_id)
    if row is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Festival not found.")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, field, value)
    db.commit()
    return {"data": {"id": str(row.id), "is_date_verified": row.is_date_verified}}
