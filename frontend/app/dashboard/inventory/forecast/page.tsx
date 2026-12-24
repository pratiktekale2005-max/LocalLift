"use client";

import Link from "next/link";
import { ArrowLeft, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { inventoryApi, type ForecastItem } from "@/lib/api-phase4";

export default function InventoryForecastPage() {
  const [days, setDays] = useState(30);
  const [items, setItems] = useState<ForecastItem[]>([]);
  const [disclaimer, setDisclaimer] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    inventoryApi
      .forecast(days)
      .then((res) => {
        setItems(res.data);
        setDisclaimer(res.meta.disclaimer);
      })
      .finally(() => setLoading(false));
  }, [days]);

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <Link href="/dashboard/inventory" className="inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline">
            <ArrowLeft className="h-3.5 w-3.5" /> Back to Inventory
          </Link>
          <h1 className="mt-1 text-2xl font-bold text-navy">Stock Demand Forecast</h1>
          <p className="text-sm text-text-secondary">
            Simple moving-average estimates based on recorded non-cancelled orders.
          </p>
        </div>
        <Select className="w-40" value={String(days)} onChange={(e) => setDays(Number(e.target.value))}>
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 90 days</option>
        </Select>
      </div>

      {disclaimer && (
        <div className="rounded-2xl border border-warning/30 bg-warning-soft px-4 py-2.5 text-xs text-warning">
          {disclaimer}
        </div>
      )}

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <Card className="py-10 text-center text-sm text-text-secondary">No products available to forecast.</Card>
      ) : (
        <div className="grid gap-4 md:grid-cols-2">
          {items.map((f) => (
            <Card key={f.product_id} className="space-y-2 p-5">
              <div className="flex items-start justify-between gap-2">
                <h3 className="font-semibold text-navy">{f.name}</h3>
                <Badge variant={f.velocity === "fast_moving" ? "warning" : "neutral"}>
                  {f.velocity.replaceAll("_", " ")}
                </Badge>
              </div>
              <div className="grid grid-cols-3 gap-2 text-xs">
                <div className="rounded-xl bg-surface-muted p-2.5">
                  <p className="text-text-secondary">Current</p>
                  <p className="font-bold text-navy">{f.current_stock}</p>
                </div>
                <div className="rounded-xl bg-surface-muted p-2.5">
                  <p className="text-text-secondary">Est. Days Left</p>
                  <p className="font-bold text-navy">{f.estimated_days_of_stock ?? "—"}</p>
                </div>
                <div className="rounded-xl bg-surface-muted p-2.5">
                  <p className="text-text-secondary">Suggested Reorder</p>
                  <p className="font-bold text-primary">{f.suggested_reorder_qty}</p>
                </div>
              </div>
              <p className="text-xs text-text-secondary">
                {f.explanation} · Confidence: <strong>{f.confidence}</strong>
              </p>
            </Card>
          ))}
        </div>
      )}
    </DashboardShell>
  );
}
