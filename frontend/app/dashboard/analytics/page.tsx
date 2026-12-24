"use client";

import { AlertCircle, Download, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Card } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { ApiError } from "@/lib/api";
import { analyticsApi, type AnalyticsOverview } from "@/lib/api-phase4";

export default function AnalyticsPage() {
  const [preset, setPreset] = useState("last_30d");
  const [dateFrom, setDateFrom] = useState("");
  const [dateTo, setDateTo] = useState("");
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (preset === "custom" && (!dateFrom || !dateTo)) return;
    setLoading(true);
    setError(null);
    analyticsApi
      .overview(preset, dateFrom || undefined, dateTo || undefined)
      .then((res) => setData(res.data))
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load analytics."))
      .finally(() => setLoading(false));
  }, [preset, dateFrom, dateTo]);

  const maxDaily = Math.max(
    1,
    ...(data?.daily_sales.map((d) => Number(d.net_sales)) ?? [0])
  );
  const maxProd = Math.max(
    1,
    ...(data?.top_products.map((p) => Number(p.revenue)) ?? [0])
  );

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Business Analytics</h1>
          <p className="text-sm text-text-secondary">
            Real database-backed sales, order, enquiry, and customer metrics (cancelled orders excluded from revenue).
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Select className="w-40" value={preset} onChange={(e) => setPreset(e.target.value)}>
            <option value="today">Today</option>
            <option value="last_7d">Last 7 days</option>
            <option value="last_30d">Last 30 days</option>
            <option value="this_month">This month</option>
            <option value="previous_month">Previous month</option>
            <option value="custom">Custom range</option>
          </Select>
          {preset === "custom" && (
            <>
              <Input type="date" className="w-36" value={dateFrom} onChange={(e) => setDateFrom(e.target.value)} />
              <Input type="date" className="w-36" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
            </>
          )}
          <a
            href={analyticsApi.csvUrl(preset, dateFrom || undefined, dateTo || undefined)}
            className="inline-flex h-11 items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-4 text-sm font-medium text-navy hover:bg-surface-muted"
          >
            <Download className="h-4 w-4 text-primary" />
            CSV
          </a>
        </div>
      </div>

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {loading || !data ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : (
        <>
          <p className="text-xs text-text-secondary">
            Showing range: <strong>{data.range_label}</strong> ({data.timezone}) · Net sales represent recorded manual/enquiry orders, not verified online payments.
          </p>

          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            <Card className="p-4">
              <p className="text-xs text-text-secondary">Net Sales</p>
              <p className="mt-1 text-2xl font-bold text-navy">₹{data.metrics.net_sales}</p>
              <p className="text-[11px] text-text-secondary">Gross ₹{data.metrics.gross_sales} · Disc ₹{data.metrics.discounts}</p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-text-secondary">Orders (Total / Cancelled)</p>
              <p className="mt-1 text-2xl font-bold text-navy">
                {data.metrics.total_orders} / {data.metrics.cancelled_orders}
              </p>
              <p className="text-[11px] text-text-secondary">AOV: ₹{data.metrics.average_order_value}</p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-text-secondary">Enquiry Conversion</p>
              <p className="mt-1 text-2xl font-bold text-primary">{data.metrics.enquiry_conversion_rate}%</p>
              <p className="text-[11px] text-text-secondary">
                {data.metrics.converted_enquiries} of {data.metrics.total_enquiries} converted
              </p>
            </Card>
            <Card className="p-4">
              <p className="text-xs text-text-secondary">New / Returning Customers</p>
              <p className="mt-1 text-2xl font-bold text-navy">{data.metrics.new_customers}</p>
              <p className="text-[11px] text-text-secondary">{data.metrics.returning_customer_pct}% returning</p>
            </Card>
          </div>

          <div className="grid gap-6 lg:grid-cols-2">
            <Card>
              <h2 className="text-base font-semibold text-navy">Daily Net Sales Trend</h2>
              {data.daily_sales.length === 0 ? (
                <p className="mt-6 text-center text-sm text-text-secondary">No non-cancelled orders in this range.</p>
              ) : (
                <div className="mt-4 flex h-44 items-end gap-2">
                  {data.daily_sales.map((pt) => {
                    const pct = Math.max(6, Math.round((Number(pt.net_sales) / maxDaily) * 100));
                    return (
                      <div key={pt.date} className="flex flex-1 flex-col items-center gap-1" title={`${pt.date}: ₹${pt.net_sales}`}>
                        <div className="w-full rounded-t-lg bg-primary" style={{ height: `${pct}%` }} />
                        <span className="text-[10px] text-text-secondary">{pt.date.slice(5)}</span>
                      </div>
                    );
                  })}
                </div>
              )}
            </Card>

            <Card>
              <h2 className="text-base font-semibold text-navy">Top-Selling Products</h2>
              {data.top_products.length === 0 ? (
                <p className="mt-6 text-center text-sm text-text-secondary">No product sales recorded yet.</p>
              ) : (
                <div className="mt-4 space-y-3">
                  {data.top_products.slice(0, 6).map((p) => {
                    const pct = Math.max(5, Math.round((Number(p.revenue) / maxProd) * 100));
                    return (
                      <div key={p.name}>
                        <div className="flex justify-between text-xs">
                          <span className="font-medium text-navy">{p.name} ({p.units_sold})</span>
                          <span className="font-semibold text-primary">₹{p.revenue}</span>
                        </div>
                        <div className="mt-1 h-2.5 w-full overflow-hidden rounded-full bg-surface-muted">
                          <div className="h-full rounded-full bg-primary" style={{ width: `${pct}%` }} />
                        </div>
                      </div>
                    );
                  })}
                </div>
              )}
            </Card>
          </div>
        </>
      )}
    </DashboardShell>
  );
}
