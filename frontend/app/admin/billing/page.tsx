"use client";

import Link from "next/link";
import { AlertCircle, ArrowLeft, CreditCard, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { BrandLogo } from "@/components/layout/brand-logo";
import { Card } from "@/components/ui/card";
import { ApiError } from "@/lib/api";
import { adminBillingApi, type AdminBillingOverview } from "@/lib/api-phase5";

export default function AdminBillingPage() {
  const [data, setData] = useState<AdminBillingOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminBillingApi
      .overview()
      .then((res) => setData(res.data))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Access denied."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen bg-surface-muted px-4 py-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <BrandLogo />
          <Link href="/admin" className="inline-flex h-10 items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-4 text-sm font-medium text-navy">
            <ArrowLeft className="h-4 w-4" /> Admin Overview
          </Link>
        </div>

        <Card>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-navy">
            <CreditCard className="h-6 w-6 text-primary" />
            Super Admin Billing Panel
          </h1>
          <p className="text-sm text-text-secondary">
            Aggregate SaaS subscriptions, MRR estimate, and failed payments (no raw card/UPI credentials).
          </p>
        </Card>

        {loading ? (
          <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
        ) : error ? (
          <div role="alert" className="flex items-center gap-2 rounded-2xl border border-error/25 bg-error-soft p-4 text-sm text-error">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        ) : data ? (
          <>
            <div className="grid grid-cols-2 gap-4 md:grid-cols-3">
              <Card><p className="text-xs text-text-secondary">Total Subscriptions</p><p className="mt-1 text-2xl font-bold text-navy">{data.total_subscriptions}</p></Card>
              <Card><p className="text-xs text-text-secondary">Active Paid</p><p className="mt-1 text-2xl font-bold text-success">{data.active_paid_subscriptions}</p></Card>
              <Card><p className="text-xs text-text-secondary">Free Users</p><p className="mt-1 text-2xl font-bold text-navy">{data.free_users}</p></Card>
              <Card><p className="text-xs text-text-secondary">Est. MRR</p><p className="mt-1 text-2xl font-bold text-primary">₹{data.estimated_mrr_inr}</p></Card>
              <Card><p className="text-xs text-text-secondary">Failed Payments</p><p className="mt-1 text-2xl font-bold text-error">{data.failed_payments}</p></Card>
              <Card><p className="text-xs text-text-secondary">Cancellations</p><p className="mt-1 text-2xl font-bold text-warning">{data.cancellations}</p></Card>
            </div>
            <Card>
              <h2 className="text-base font-semibold text-navy">Plan Distribution</h2>
              <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-4">
                {Object.entries(data.plan_distribution).map(([code, count]) => (
                  <div key={code} className="rounded-xl bg-surface-muted p-3 text-center">
                    <p className="text-xs uppercase text-text-secondary">{code}</p>
                    <p className="text-xl font-bold text-navy">{count}</p>
                  </div>
                ))}
              </div>
            </Card>
          </>
        ) : null}
      </div>
    </div>
  );
}
