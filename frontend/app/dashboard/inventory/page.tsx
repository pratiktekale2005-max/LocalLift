"use client";

import Link from "next/link";
import { AlertCircle, CheckCircle2, Loader2, TrendingUp } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { ApiError } from "@/lib/api";
import { inventoryApi, type InventoryItem, type StockMovement } from "@/lib/api-phase4";

export default function InventoryPage() {
  const [items, setItems] = useState<InventoryItem[]>([]);
  const [movements, setMovements] = useState<StockMovement[]>([]);
  const [meta, setMeta] = useState({ total_products: 0, low_stock_count: 0, out_of_stock_count: 0 });
  const [alertFilter, setAlertFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [productId, setProductId] = useState("");
  const [delta, setDelta] = useState("");
  const [movementType, setMovementType] = useState("purchase");
  const [reason, setReason] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [inv, mov] = await Promise.all([
        inventoryApi.list(alertFilter || undefined),
        inventoryApi.movements(30),
      ]);
      setItems(inv.data);
      setMeta(inv.meta);
      setMovements(mov.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load inventory.");
    } finally {
      setLoading(false);
    }
  }, [alertFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleAdjust = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    const num = Number(delta);
    if (!productId || !Number.isInteger(num) || num === 0) {
      setError("Select a product and enter a non-zero whole number adjustment.");
      return;
    }
    try {
      await inventoryApi.adjust({
        product_id: productId,
        quantity_change: num,
        movement_type: movementType,
        reason: reason || undefined,
      });
      setDelta("");
      setReason("");
      setFeedback("Stock updated and movement recorded.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Adjustment failed.");
    }
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Inventory Management</h1>
          <p className="text-sm text-text-secondary">
            Track current stock, thresholds, and immutable stock movement history.
          </p>
        </div>
        <Link
          href="/dashboard/inventory/forecast"
          className="inline-flex h-10 items-center gap-2 rounded-xl border border-border-subtle bg-white px-4 text-sm font-medium text-navy hover:bg-surface-muted"
        >
          <TrendingUp className="h-4 w-4 text-primary" />
          Stock Forecast
        </Link>
      </div>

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

      <div className="grid grid-cols-3 gap-4">
        <Card className="p-4">
          <p className="text-xs text-text-secondary">Tracked Products</p>
          <p className="mt-1 text-2xl font-bold text-navy">{meta.total_products}</p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-text-secondary">Low Stock</p>
          <p className="mt-1 text-2xl font-bold text-warning">{meta.low_stock_count}</p>
        </Card>
        <Card className="p-4">
          <p className="text-xs text-text-secondary">Out of Stock</p>
          <p className="mt-1 text-2xl font-bold text-error">{meta.out_of_stock_count}</p>
        </Card>
      </div>

      <Card>
        <h2 className="text-base font-semibold text-navy">Record Stock Adjustment</h2>
        <form onSubmit={handleAdjust} className="mt-4 grid gap-3 sm:grid-cols-4">
          <Select required value={productId} onChange={(e) => setProductId(e.target.value)}>
            <option value="">Select product *</option>
            {items.map((it) => (
              <option key={it.product_id} value={it.product_id}>
                {it.name} ({it.stock_quantity})
              </option>
            ))}
          </Select>
          <Input
            required
            type="number"
            placeholder="+10 or -3"
            value={delta}
            onChange={(e) => setDelta(e.target.value)}
          />
          <Select value={movementType} onChange={(e) => setMovementType(e.target.value)}>
            <option value="purchase">Purchase (+)</option>
            <option value="return">Return (+)</option>
            <option value="damage">Damage (-)</option>
            <option value="manual_adjustment">Manual Adjustment</option>
            <option value="initial_stock">Initial Stock</option>
          </Select>
          <Button type="submit">Apply Adjustment</Button>
          <div className="sm:col-span-4">
            <Input
              placeholder="Reason (optional, e.g., Supplier restock)"
              value={reason}
              onChange={(e) => setReason(e.target.value)}
            />
          </div>
        </form>
      </Card>

      <div className="flex gap-2">
        {["", "low_stock", "out_of_stock", "healthy"].map((f) => (
          <button
            key={f || "all"}
            type="button"
            onClick={() => setAlertFilter(f)}
            className={`rounded-full px-3.5 py-1.5 text-xs font-medium cursor-pointer ${
              alertFilter === f ? "bg-primary text-white" : "border border-border-subtle bg-white text-text-secondary"
            }`}
          >
            {f === "" ? "All" : f.replaceAll("_", " ")}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-border-subtle bg-surface-muted text-xs text-text-secondary">
              <tr>
                <th className="px-4 py-3">Product</th>
                <th className="px-4 py-3">Current Stock</th>
                <th className="px-4 py-3">Threshold</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Suggested Reorder</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border-subtle">
              {items.length === 0 ? (
                <tr><td colSpan={5} className="px-4 py-8 text-center text-text-secondary">No products match this filter.</td></tr>
              ) : (
                items.map((it) => (
                  <tr key={it.product_id}>
                    <td className="px-4 py-3 font-medium text-navy">{it.name}</td>
                    <td className="px-4 py-3 font-semibold text-navy">{it.stock_quantity}</td>
                    <td className="px-4 py-3 text-text-secondary">{it.low_stock_threshold}</td>
                    <td className="px-4 py-3">
                      <Badge variant={it.stock_state === "healthy" ? "success" : "warning"}>
                        {it.stock_state.replaceAll("_", " ")}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-text-secondary">{it.reorder_quantity}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </Card>
      )}

      <Card>
        <h2 className="text-base font-semibold text-navy">Recent Stock Movements</h2>
        {movements.length === 0 ? (
          <p className="mt-3 text-sm text-text-secondary">No stock movements recorded yet.</p>
        ) : (
          <ul className="mt-3 divide-y divide-border-subtle text-sm">
            {movements.map((m) => (
              <li key={m.id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <div>
                  <span className="font-medium text-navy">{m.product_name}</span>
                  <span className="ml-2 text-xs text-text-secondary">
                    ({m.movement_type.replaceAll("_", " ")}) {m.reason ? `· ${m.reason}` : ""}
                  </span>
                </div>
                <span className="text-xs font-semibold">
                  {m.previous_quantity} → {m.new_quantity}{" "}
                  <span className={m.quantity_change >= 0 ? "text-success" : "text-error"}>
                    ({m.quantity_change >= 0 ? `+${m.quantity_change}` : m.quantity_change})
                  </span>
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </DashboardShell>
  );
}
