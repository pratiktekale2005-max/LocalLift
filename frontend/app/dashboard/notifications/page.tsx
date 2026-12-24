"use client";

import { Bell, CheckCheck, Loader2, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/input";
import { notificationsApi, type AppNotification } from "@/lib/api-phase4";

export default function NotificationsPage() {
  const [items, setItems] = useState<AppNotification[]>([]);
  const [unread, setUnread] = useState(0);
  const [category, setCategory] = useState("");
  const [loading, setLoading] = useState(true);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await notificationsApi.list(category || undefined);
      setItems(res.data);
      setUnread(res.meta.unread_count);
    } finally {
      setLoading(false);
    }
  }, [category]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-navy">
            <Bell className="h-6 w-6 text-primary" />
            Notifications
          </h1>
          <p className="text-sm text-text-secondary">
            Real alerts generated from low stock, enquiries, orders, and business insights ({unread} unread).
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Select className="w-44" value={category} onChange={(e) => setCategory(e.target.value)}>
            <option value="">All categories</option>
            <option value="low_stock">Low stock</option>
            <option value="out_of_stock">Out of stock</option>
            <option value="new_enquiry">New enquiry</option>
            <option value="new_order">New order</option>
            <option value="order_status">Order status</option>
            <option value="insight">Business insight</option>
          </Select>
          <Button
            variant="outline"
            size="sm"
            onClick={async () => {
              await notificationsApi.markAllRead();
              await load();
            }}
          >
            <CheckCheck className="h-4 w-4" /> Mark all read
          </Button>
        </div>
      </div>

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : items.length === 0 ? (
        <Card className="py-12 text-center text-sm text-text-secondary">
          No notifications yet. Events like low stock, new enquiries, or new orders will appear here.
        </Card>
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <Card key={n.id} className={`p-4 ${n.is_read ? "opacity-80" : "border-primary/30"}`}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm font-semibold text-navy">{n.title}</h3>
                    <Badge variant={n.is_read ? "neutral" : "primary"}>{n.category.replaceAll("_", " ")}</Badge>
                  </div>
                  <p className="mt-1 text-xs text-text-secondary">{n.body}</p>
                </div>
                <div className="flex gap-1.5">
                  {!n.is_read && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={async () => {
                        await notificationsApi.markRead(n.id);
                        await load();
                      }}
                    >
                      Read
                    </Button>
                  )}
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={async () => {
                      await notificationsApi.dismiss(n.id);
                      await load();
                    }}
                  >
                    <X className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </DashboardShell>
  );
}
