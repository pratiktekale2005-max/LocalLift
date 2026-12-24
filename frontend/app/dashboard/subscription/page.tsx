"use client";

import Link from "next/link";
import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ApiError } from "@/lib/api";
import {
  billingApi,
  type SubscriptionInfo,
  type SubscriptionPlanItem,
} from "@/lib/api-phase5";

export default function SubscriptionPage() {
  const [sub, setSub] = useState<SubscriptionInfo | null>(null);
  const [plans, setPlans] = useState<SubscriptionPlanItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sRes, pRes] = await Promise.all([billingApi.subscription(), billingApi.listPlans()]);
      setSub(sRes.data);
      setPlans(pRes.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load subscription.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleSelectPlan = async (planCode: string) => {
    setError(null);
    setFeedback(null);
    try {
      const res = await billingApi.checkout(planCode);
      if (!res.data.requires_payment) {
        setFeedback("Plan updated to Free. Existing data is safely preserved.");
        await load();
      } else {
        setFeedback(`Payment order ${res.data.provider_order_id} created (test mode: ${String(res.data.is_test_mode)}). Complete checkout via Razorpay.`);
      }
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Unable to change plan.");
    }
  };

  const handleCancel = async () => {
    if (!window.confirm("Cancel your paid subscription at the end of the current period?")) return;
    await billingApi.cancel();
    setFeedback("Subscription marked cancelled.");
    await load();
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Subscription &amp; Usage</h1>
          <p className="text-sm text-text-secondary">
            Manage your LocalLift SaaS plan and monitor real usage limits.
          </p>
        </div>
        <Link href="/dashboard/billing/history" className="inline-flex h-10 items-center rounded-xl border border-border-subtle bg-white px-4 text-sm font-medium text-navy hover:bg-surface-muted">
          Billing History
        </Link>
      </div>

      {sub && !sub.payment_gateway_configured && (
        <div className="rounded-2xl border border-warning/30 bg-warning-soft px-4 py-3 text-xs text-warning">
          Razorpay test credentials are not configured in <code>backend/.env</code> yet. Paid upgrades remain disabled until gateway keys and webhook verification are set.
        </div>
      )}

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {feedback && (
        <div className="flex items-center gap-2 rounded-xl border border-success/25 bg-success-soft p-3 text-sm text-success">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{feedback}</span>
        </div>
      )}

      {loading || !sub ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : (
        <>
          <Card>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div>
                <Badge variant="primary">{sub.status.toUpperCase()}</Badge>
                <h2 className="mt-2 text-xl font-bold text-navy">
                  Current Plan: {sub.plan?.name ?? "Free"} (₹{Number(sub.plan?.price_monthly_inr ?? 0).toFixed(0)}/month)
                </h2>
                {sub.current_period_end && (
                  <p className="text-xs text-text-secondary">Period ends: {sub.current_period_end.slice(0, 10)}</p>
                )}
              </div>
              {sub.plan && sub.plan.code !== "free" && (
                <Button variant="outline" size="sm" onClick={() => void handleCancel()}>
                  Cancel Subscription
                </Button>
              )}
            </div>

            <div className="mt-5 grid gap-4 sm:grid-cols-3">
              <div className="rounded-2xl bg-surface-muted p-4">
                <p className="text-xs text-text-secondary">Products Used</p>
                <p className="mt-1 text-lg font-bold text-navy">
                  {sub.usage.products_count} / {sub.entitlements.max_products === -1 ? "∞" : sub.entitlements.max_products ?? "—"}
                </p>
              </div>
              <div className="rounded-2xl bg-surface-muted p-4">
                <p className="text-xs text-text-secondary">AI Requests (Month)</p>
                <p className="mt-1 text-lg font-bold text-navy">
                  {sub.usage.ai_requests_this_month} / {sub.entitlements.monthly_ai_requests ?? "—"}
                </p>
              </div>
              <div className="rounded-2xl bg-surface-muted p-4">
                <p className="text-xs text-text-secondary">Active Members</p>
                <p className="mt-1 text-lg font-bold text-navy">
                  {sub.usage.staff_count} / {sub.entitlements.max_staff ?? "—"}
                </p>
              </div>
            </div>
          </Card>

          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {plans.map((p) => {
              const isCurrent = sub.plan?.code === p.code;
              return (
                <Card key={p.code} className={`flex flex-col ${isCurrent ? "border-2 border-primary" : ""}`}>
                  <h3 className="font-semibold text-navy">{p.name}</h3>
                  <p className="mt-1 text-2xl font-bold text-navy">₹{Number(p.price_monthly_inr).toFixed(0)}<span className="text-xs font-normal text-text-secondary">/mo</span></p>
                  <p className="mt-2 flex-1 text-xs text-text-secondary">{p.description}</p>
                  <Button
                    className="mt-4 w-full"
                    variant={isCurrent ? "outline" : "primary"}
                    disabled={isCurrent}
                    onClick={() => void handleSelectPlan(p.code)}
                  >
                    {isCurrent ? "Current Plan" : Number(p.price_monthly_inr) === 0 ? "Switch to Free" : "Upgrade"}
                  </Button>
                </Card>
              );
            })}
          </div>
        </>
      )}
    </DashboardShell>
  );
}
