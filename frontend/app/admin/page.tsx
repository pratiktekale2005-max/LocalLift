"use client";

import Link from "next/link";
import { AlertCircle, ArrowRight, Loader2, Shield } from "lucide-react";
import { useEffect, useState } from "react";

import { AdminNav } from "@/components/admin/admin-nav";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { ApiError } from "@/lib/api";
import { adminApi, type AdminOverview } from "@/lib/api-phase4";

export default function AdminOverviewPage() {
  const [data, setData] = useState<AdminOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    adminApi
      .overview()
      .then((res) => setData(res.data))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Access denied."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen bg-surface-muted px-4 py-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <AdminNav />

        <Card>
          <div className="flex items-center gap-2">
            <Shield className="h-6 w-6 text-primary" />
            <h1 className="text-2xl font-bold text-navy">Platform Super Admin Overview</h1>
          </div>
          <p className="mt-1 text-sm text-text-secondary">
            Aggregate usage statistics only — private tenant customer records are never exposed here.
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
              <Card><p className="text-xs text-text-secondary">Businesses</p><p className="mt-1 text-2xl font-bold text-navy">{data.total_businesses}</p></Card>
              <Card><p className="text-xs text-text-secondary">Users</p><p className="mt-1 text-2xl font-bold text-navy">{data.total_users}</p></Card>
              <Card><p className="text-xs text-text-secondary">Database Health</p><Badge variant={data.database_health.status === "connected" ? "success" : "warning"} className="mt-2">{data.database_health.status}</Badge></Card>
              <Card><p className="text-xs text-text-secondary">AI Requests (Total)</p><p className="mt-1 text-2xl font-bold text-primary">{data.ai_requests_total}</p></Card>
              <Card><p className="text-xs text-text-secondary">AI Failures</p><p className="mt-1 text-2xl font-bold text-error">{data.ai_requests_failed}</p></Card>
              <Card><p className="text-xs text-text-secondary">Marketing Drafts</p><p className="mt-1 text-2xl font-bold text-navy">{data.generated_marketing_drafts}</p></Card>
              <Card><p className="text-xs text-text-secondary">Inventory Movements</p><p className="mt-1 text-2xl font-bold text-navy">{data.inventory_movements_total}</p></Card>
            </div>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {[
                { href: "/admin/businesses", title: "Manage Businesses", desc: "View, activate, or suspend tenant accounts." },
                { href: "/admin/reviews", title: "Review Moderation", desc: "Approve, reject, or review flagged feedback." },
                { href: "/admin/support", title: "Support Tickets", desc: "Triage tickets, reply, and add internal notes." },
                { href: "/admin/billing", title: "Billing & MRR", desc: "Track active paid plans and failed payments." },
                { href: "/admin/audit-logs", title: "Security Audit Logs", desc: "Inspect recent sensitive platform events." },
              ].map((card) => (
                <Link key={card.href} href={card.href} className="block rounded-2xl border border-border-subtle bg-white p-5 transition-shadow hover:shadow-sm">
                  <p className="flex items-center justify-between text-sm font-semibold text-navy">
                    {card.title}
                    <ArrowRight className="h-4 w-4 text-primary" />
                  </p>
                  <p className="mt-1 text-xs text-text-secondary">{card.desc}</p>
                </Link>
              ))}
            </div>
          </>
        ) : null}
      </div>
    </div>
  );
}
