from abc import ABC, abstractmethod
from dataclasses import dataclass
import time
import uuid

from fastapi import HTTPException, status
import httpx
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.models.ai import AIUsageLog


@dataclass
class AIResult:
    text: str
    provider: str
    model: str
    estimated_tokens: int
    latency_ms: int


class LLMProvider(ABC):
    provider_name: str
    model_name: str

    @abstractmethod
    def complete(self, *, system_prompt: str, user_prompt: str, timeout_seconds: int) -> AIResult:
        """Generate completion text from the configured LLM provider."""


class UnconfiguredProvider(LLMProvider):
    provider_name = "none"
    model_name = "none"

    def complete(self, *, system_prompt: str, user_prompt: str, timeout_seconds: int) -> AIResult:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={
                "code": "AI_NOT_CONFIGURED",
                "message": (
                    "AI provider is not configured. Set AI_PROVIDER (gemini or openai) and its "
                    "server-side API key in backend/.env. All non-AI features continue working normally."
                ),
            },
        )


class GeminiProvider(LLMProvider):
    provider_name = "gemini"

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model_name = model

    def complete(self, *, system_prompt: str, user_prompt: str, timeout_seconds: int) -> AIResult:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model_name}:generateContent"
        )
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.6, "maxOutputTokens": 900},
        }
        start = time.monotonic()
        try:
            with httpx.Client(timeout=timeout_seconds) as client:
                resp = client.post(url, params={"key": self.api_key}, json=payload)
            resp.raise_for_status()
            body = resp.json()
            candidates = body.get("candidates") or []
            parts = (candidates[0].get("content") or {}).get("parts") or [] if candidates else []
            text = "".join(str(p.get("text", "")) for p in parts).strip()
            if not text:
                raise ValueError("Empty response from Gemini")
            tokens = (body.get("usageMetadata") or {}).get("totalTokenCount") or max(
                (len(system_prompt) + len(user_prompt) + len(text)) // 4, 1
            )
            return AIResult(
                text=text,
                provider=self.provider_name,
                model=self.model_name,
                estimated_tokens=int(tokens),
                latency_ms=int((time.monotonic() - start) * 1000),
            )
        except httpx.TimeoutException as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail={"code": "AI_TIMEOUT", "message": "AI request timed out. Please try again."},
            ) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={"code": "AI_PROVIDER_ERROR", "message": "AI service failed to respond cleanly."},
            ) from exc


class OpenAIProvider(LLMProvider):
    provider_name = "openai"

    def __init__(self, api_key: str, model: str) -> None:
        self.api_key = api_key
        self.model_name = model

    def complete(self, *, system_prompt: str, user_prompt: str, timeout_seconds: int) -> AIResult:
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": self.model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.6,
            "max_tokens": 900,
        }
        start = time.monotonic()
        try:
            with httpx.Client(timeout=timeout_seconds) as client:
                resp = client.post(
                    url,
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json=payload,
                )
            resp.raise_for_status()
            body = resp.json()
            choices = body.get("choices") or []
            text = ((choices[0].get("message") or {}).get("content") or "").strip() if choices else ""
            if not text:
                raise ValueError("Empty response from OpenAI")
            tokens = (body.get("usage") or {}).get("total_tokens") or max(
                (len(system_prompt) + len(user_prompt) + len(text)) // 4, 1
            )
            return AIResult(
                text=text,
                provider=self.provider_name,
                model=self.model_name,
                estimated_tokens=int(tokens),
                latency_ms=int((time.monotonic() - start) * 1000),
            )
        except httpx.TimeoutException as exc:
            raise HTTPException(
                status_code=status.HTTP_504_GATEWAY_TIMEOUT,
                detail={"code": "AI_TIMEOUT", "message": "AI request timed out. Please try again."},
            ) from exc
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail={"code": "AI_PROVIDER_ERROR", "message": "AI service failed to respond cleanly."},
            ) from exc


def get_ai_provider(settings: Settings) -> LLMProvider:
    if settings.AI_PROVIDER == "gemini" and settings.GEMINI_API_KEY:
        return GeminiProvider(settings.GEMINI_API_KEY, settings.GEMINI_MODEL)
    if settings.AI_PROVIDER == "openai" and settings.OPENAI_API_KEY:
        return OpenAIProvider(settings.OPENAI_API_KEY, settings.OPENAI_MODEL)
    return UnconfiguredProvider()


def check_monthly_quota(db: Session, business_id: uuid.UUID, monthly_limit: int) -> int:
    from datetime import datetime, timezone

    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    used = (
        db.scalar(
            select(func.count(AIUsageLog.id)).where(
                AIUsageLog.business_id == business_id,
                AIUsageLog.created_at >= month_start,
                AIUsageLog.status == "success",
            )
        )
        or 0
    )
    if used >= monthly_limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail={
                "code": "AI_QUOTA_EXCEEDED",
                "message": f"Monthly AI usage limit reached ({used}/{monthly_limit}).",
            },
        )
    return used


def run_ai_completion(
    db: Session,
    *,
    settings: Settings,
    business_id: uuid.UUID,
    user_id: uuid.UUID,
    feature: str,
    language: str,
    system_prompt: str,
    user_prompt: str,
) -> AIResult:
    check_monthly_quota(db, business_id, settings.AI_MONTHLY_LIMIT)
    provider = get_ai_provider(settings)
    try:
        result = provider.complete(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            timeout_seconds=settings.AI_REQUEST_TIMEOUT_SECONDS,
        )
    except HTTPException as exc:
        err_code = exc.detail.get("code") if isinstance(exc.detail, dict) else "AI_ERROR"
        db.add(
            AIUsageLog(
                business_id=business_id,
                user_id=user_id,
                feature=feature,
                provider=provider.provider_name,
                model=provider.model_name,
                language=language,
                status="error",
                error_code=str(err_code)[:64],
            )
        )
        db.commit()
        raise

    db.add(
        AIUsageLog(
            business_id=business_id,
            user_id=user_id,
            feature=feature,
            provider=result.provider,
            model=result.model,
            language=language,
            estimated_tokens=result.estimated_tokens,
            latency_ms=result.latency_ms,
            status="success",
        )
    )
    db.commit()
    return result
