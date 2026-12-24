"use client";

import Link from "next/link";
import { ArrowLeft, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { billingApi, type BillingHistoryData } from "@/lib/api-phase5";

export default function BillingHistoryPage() {
  const [data, setData] = useState<BillingHistoryData | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    billingApi
      .history()
      .then((res) => setData(res.data))
      .finally(() => setLoading(false));
  }, []);

  return (
    <DashboardShell>
      <div>
        <Link href="/dashboard/billing" className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline">
          <ArrowLeft className="h-3.5 w-3.5" /> Back to Billing
        </Link>
        <h1 className="mt-1 text-2xl font-bold text-navy">Billing &amp; Payment History</h1>
        <p className="text-sm text-text-secondary">LocalLift SaaS subscription receipts and gateway order records.</p>
      </div>

      {loading || !data ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : (
        <div className="space-y-6">
          <Card>
            <h2 className="text-base font-semibold text-navy">Subscription Receipts</h2>
            {data.receipts.length === 0 ? (
              <p className="mt-3 text-sm text-text-secondary">No paid subscription receipts yet.</p>
            ) : (
              <ul className="mt-3 divide-y divide-border-subtle text-sm">
                {data.receipts.map((r) => (
                  <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                    <div>
                      <p className="font-semibold text-navy">{r.receipt_number} · {r.plan_name}</p>
                      <p className="text-xs text-text-secondary">{r.period_label ?? r.issued_at.slice(0, 10)}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge variant="success">{r.status}</Badge>
                      <span className="font-bold text-navy">₹{r.amount_inr}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card>
            <h2 className="text-base font-semibold text-navy">Payment Transactions</h2>
            {data.transactions.length === 0 ? (
              <p className="mt-3 text-sm text-text-secondary">No payment transactions recorded yet.</p>
            ) : (
              <ul className="mt-3 divide-y divide-border-subtle text-sm">
                {data.transactions.map((t) => (
                  <li key={t.id} className="flex flex-wrap items-center justify-between gap-2 py-3">
                    <div>
                      <p className="font-medium text-navy">{t.provider_order_id} ({t.provider})</p>
                      <p className="text-xs text-text-secondary">{t.created_at.slice(0, 10)} · Test Mode: {t.is_test_mode ? "Yes" : "No"}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <Badge variant={t.status === "captured" ? "success" : t.status === "failed" ? "warning" : "neutral"}>{t.status}</Badge>
                      <span className="font-bold text-navy">₹{t.amount_inr}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}
    </DashboardShell>
  );
}
