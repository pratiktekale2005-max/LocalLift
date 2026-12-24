# LocalLift — Payment Gateway Integration (Razorpay Test Mode)

## 1. Provider Abstraction (`backend/app/services/payments.py`)
- `PaymentProvider` interface supports `RazorpayProvider` first and allows future providers (Cashfree, Stripe, PhonePe) without rewriting billing logic.
- When `PAYMENT_PROVIDER=none` or Razorpay keys are absent, checkout creation returns `503 PAYMENT_NOT_CONFIGURED` cleanly without fabricating orders or charging cards.

## 2. Verification & Idempotency
1. **Create Order:** Backend looks up authoritative `SubscriptionPlan.price_monthly_inr` (ignores any client amount!) and creates a Razorpay order in paise (`int(price * 100)`).
2. **Verify Checkout Signature:** HMAC-SHA256 of `f"{order_id}|{payment_id}"` using `RAZORPAY_KEY_SECRET`, compared in constant time (`hmac.compare_digest`).
3. **Webhook Verification:** HMAC-SHA256 of raw request body using `RAZORPAY_WEBHOOK_SECRET` matched against `X-Razorpay-Signature`.
4. **Idempotency:** Every webhook event inserts its `provider_event_id` into `payment_webhook_events` (`UNIQUE`). Duplicate deliveries return `200 OK` (`{"duplicate": true}`) with zero double activation!
5. **No Sensitive Storage:** LocalLift never stores card numbers, CVVs, or UPI PINs.

## 3. Razorpay Test Setup Checklist
1. Sign up at https://dashboard.razorpay.com and enable **Test Mode**.
2. Generate Test API keys (`rzp_test_...`) under *Settings → API Keys*.
3. Add a webhook pointing to `https://<your-backend>/api/v1/payments/webhooks/razorpay` subscribed to `payment.captured`, `payment.failed`, `refund.processed`.
4. Put credentials strictly in `backend/.env` (never in frontend code):
   ```text
   PAYMENT_PROVIDER=razorpay
   RAZORPAY_KEY_ID=rzp_test_...
   RAZORPAY_KEY_SECRET=...
   RAZORPAY_WEBHOOK_SECRET=...
   ```
5. Do **not** switch to live keys until business KYC, tax/GST review, and end-to-end webhook testing are completed.
