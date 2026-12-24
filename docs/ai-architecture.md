# LocalLift — AI Architecture

## 1. Provider-Independent Design
```text
FastAPI Route (/api/v1/ai/*)
  -> RBAC + Tenant Isolation + Rate Limit + Monthly Quota Check
  -> Context Builder (Business + Aggregated Metrics ONLY; NO customer PII)
  -> Prompt Template Loader (backend/app/prompts/) with Data Delimiters
  -> LLMProvider Adapter:
       ├── GeminiProvider (env: AI_PROVIDER=gemini, GEMINI_API_KEY)
       ├── OpenAIProvider (env: AI_PROVIDER=openai, OPENAI_API_KEY)
       └── UnconfiguredProvider (returns HTTP 503 with clear setup notice)
  -> AIUsageLog (provider, model, language, tokens, latency, status)
  -> Draft stored in ai_generated_contents (user edits & approves before sharing)
```

## 2. Safety & Privacy Guarantees
- **Server-side keys only:** API keys are never exposed in frontend code or API responses.
- **No fabricated claims:** System prompts explicitly forbid inventing discounts, ingredients, certifications, quality awards, customer reviews, or sales statistics.
- **Prompt-injection resistance:** All user/business text is placed inside structured `<business_data>...</business_data>` blocks with explicit instructions to treat it strictly as untrusted data.
- **No customer PII:** Customer names, phone numbers, emails, and addresses are never included in AI context payloads.
- **Read-only AI:** AI endpoints never execute direct DB writes to orders, stock, or customer records.
- **Graceful degradation:** If no provider key is set, `/api/v1/ai/status` returns `configured: false`, AI generation endpoints return `503 AI_NOT_CONFIGURED`, and all non-AI dashboard features continue working normally.
- **Usage controls:** Per-user/business sliding-window rate limit (`AI_RATE_LIMIT_PER_MINUTE`) + monthly cap (`AI_MONTHLY_LIMIT_FREE`, default `50`).
