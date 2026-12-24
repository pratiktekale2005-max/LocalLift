"use client";

import Link from "next/link";
import {
  AlertCircle,
  ExternalLink,
  Eye,
  Loader2,
  MessageSquare,
  Package,
  RefreshCw,
  ShoppingCart,
  Store,
  Users,
} from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { useAuth } from "@/hooks/use-auth";
import { useLanguage } from "@/hooks/use-language";
import { ApiError, dashboardApi, type DashboardSummary } from "@/lib/api";

export default function DashboardPage() {
  const { user, needsOnboarding } = useAuth();
  const { t } = useLanguage();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadSummary = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const data = await dashboardApi.summary();
      setSummary(data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!user || needsOnboarding) return;
    void loadSummary();
  }, [user, needsOnboarding, loadSummary]);

  const metrics = summary?.metrics;

  const kpis = [
    { label: t.dashboard.kpiProducts, value: metrics?.total_products ?? 0, sub: `${metrics?.active_products ?? 0} ${t.dashboard.kpiActiveProducts.toLowerCase()}`, icon: Package },
    { label: t.dashboard.kpiCustomers, value: metrics?.total_customers ?? 0, sub: "Active CRM records", icon: Users },
    { label: t.dashboard.kpiNewEnquiries, value: metrics?.new_enquiries ?? 0, sub: `${metrics?.total_enquiries ?? 0} total`, icon: MessageSquare },
    { label: t.dashboard.kpiPendingOrders, value: metrics?.pending_orders ?? 0, sub: `${metrics?.completed_orders ?? 0} completed`, icon: ShoppingCart },
  ];

  return (
    <DashboardShell>
      {user && !user.email_verified && (
        <div className="rounded-2xl border border-warning/30 bg-warning-soft px-4 py-3 text-sm text-warning">
          Email verification is pending for <strong>{user.email}</strong>. (In local dev, check backend logs for the verification link.)
        </div>
      )}

      <Card className="border-primary/15 bg-white">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
          <div>
            <h1 className="text-xl font-bold text-navy sm:text-2xl">
              {t.dashboard.welcomeTitle}
            </h1>
            <p className="mt-1 text-sm text-text-secondary">{t.dashboard.welcomeSubtitle}</p>
            {summary && (
              <div className="mt-2 flex flex-wrap items-center gap-2 text-xs text-text-secondary">
                <Badge variant={summary.storefront.is_public ? "success" : "warning"}>
                  <Store className="h-3 w-3" />
                  {summary.storefront.is_public ? "Storefront Live" : "Storefront Hidden"}
                </Badge>
                <span className="inline-flex items-center gap-1">
                  <Eye className="h-3.5 w-3.5 text-primary" />
                  {metrics?.storefront_views ?? 0} {t.dashboard.kpiStorefrontViews}
                </span>
              </div>
            )}
          </div>
          <div className="flex flex-wrap gap-2">
            {summary && (
              <Link
                href={`/store/${summary.storefront.slug}`}
                target="_blank"
                className="inline-flex h-10 items-center justify-center gap-1.5 rounded-xl border border-border-subtle bg-white px-4 text-sm font-medium text-navy hover:bg-surface-muted"
              >
                <ExternalLink className="h-4 w-4 text-primary" />
                {t.dashboard.openStorefront}
              </Link>
            )}
            <Link
              href="/dashboard/products"
              className="inline-flex h-10 items-center justify-center gap-1.5 rounded-xl bg-primary px-4 text-sm font-semibold text-white hover:bg-primary-hover"
            >
              <Package className="h-4 w-4" />
              {t.dashboard.addProduct}
            </Link>
          </div>
        </div>
      </Card>

      {error && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-error/25 bg-error-soft p-4 text-sm text-error">
          <span className="flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {error}
          </span>
          <Button variant="outline" size="sm" onClick={() => void loadSummary()}>
            <RefreshCw className="h-3.5 w-3.5" />
            {t.dashboard.retry}
          </Button>
        </div>
      )}

      {loading ? (
        <div className="flex items-center justify-center rounded-2xl border border-border-subtle bg-white py-12">
          <Loader2 className="h-6 w-6 animate-spin text-primary" />
        </div>
      ) : (
        <>
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            {kpis.map((kpi) => {
              const Icon = kpi.icon;
              return (
                <Card key={kpi.label} className="p-5">
                  <div className="flex items-center justify-between text-text-secondary">
                    <span className="text-xs font-medium">{kpi.label}</span>
                    <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary-soft text-primary">
                      <Icon className="h-4 w-4" />
                    </span>
                  </div>
                  <p className="mt-3 text-2xl font-bold text-navy">{kpi.value}</p>
                  <p className="mt-1 text-[11px] text-text-secondary">{kpi.sub}</p>
                </Card>
              );
            })}
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-navy">{t.dashboard.recentEnquiries}</h2>
                <Link href="/dashboard/enquiries" className="text-xs font-medium text-primary hover:underline">
                  View all →
                </Link>
              </div>
              {summary && summary.recent_enquiries.length > 0 ? (
                <ul className="mt-4 divide-y divide-border-subtle">
                  {summary.recent_enquiries.map((eq) => (
                    <li key={eq.id} className="flex items-center justify-between gap-3 py-3">
                      <div className="min-w-0">
                        <p className="truncate text-sm font-medium text-navy">{eq.name}</p>
                        <p className="truncate text-xs text-text-secondary">{eq.message}</p>
                      </div>
                      <Badge variant={eq.status === "new" ? "warning" : "neutral"}>{eq.status}</Badge>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="mt-4 rounded-2xl border border-dashed border-border-subtle bg-surface-muted px-4 py-8 text-center text-sm text-text-secondary">
                  {t.dashboard.noActivityYet}
                </div>
              )}
            </Card>

            <Card>
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-navy">{t.dashboard.recentOrders}</h2>
                <Link href="/dashboard/orders" className="text-xs font-medium text-primary hover:underline">
                  View all →
                </Link>
              </div>
              {summary && summary.recent_orders.length > 0 ? (
                <ul className="mt-4 divide-y divide-border-subtle">
                  {summary.recent_orders.map((ord) => (
                    <li key={ord.id} className="flex items-center justify-between gap-3 py-3">
                      <div className="min-w-0">
                        <p className="text-sm font-medium text-navy">
                          {ord.order_number} · {ord.customer_name}
                        </p>
                        <p className="text-xs text-text-secondary">₹{ord.total_amount}</p>
                      </div>
                      <Badge variant={ord.status === "completed" ? "success" : "primary"}>
                        {ord.status}
                      </Badge>
                    </li>
                  ))}
                </ul>
              ) : (
                <div className="mt-4 rounded-2xl border border-dashed border-border-subtle bg-surface-muted px-4 py-8 text-center text-sm text-text-secondary">
                  {t.dashboard.noActivityYet}
                </div>
              )}
            </Card>
          </div>
        </>
      )}
    </DashboardShell>
  );
}
