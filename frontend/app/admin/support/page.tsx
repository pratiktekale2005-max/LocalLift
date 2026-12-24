"use client";

import { AlertCircle, Loader2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AdminNav } from "@/components/admin/admin-nav";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Select } from "@/components/ui/input";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const csrf = () =>
  typeof document === "undefined"
    ? ""
    : decodeURIComponent(document.cookie.match(/(?:^|; )ll_csrf_token=([^;]*)/)?.[1] ?? "");

interface AdminTicket {
  id: string;
  ticket_number: string;
  subject: string;
  priority: string;
  status: string;
  messages: Array<{ id: string; author_role: string; body: string; is_internal_note: boolean }>;
}

export default function AdminSupportPage() {
  const [items, setItems] = useState<AdminTicket[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = statusFilter ? `?status=${statusFilter}` : "";
      const res = await fetch(`${API_BASE}/admin/tickets${qs}`, { credentials: "include", cache: "no-store" });
      if (!res.ok) throw new Error("Access denied or unable to load support tickets.");
      const json = (await res.json()) as { data: AdminTicket[] };
      setItems(json.data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load tickets.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const updateTicket = async (id: string, body: Record<string, unknown>) => {
    await fetch(`${API_BASE}/admin/tickets/${id}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() },
      body: JSON.stringify(body),
    });
    await load();
  };

  return (
    <div className="min-h-screen bg-surface-muted px-4 py-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <AdminNav />
        <Card className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-bold text-navy">Support Queue</h1>
          <Select className="w-48" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All statuses</option>
            <option value="open">Open</option>
            <option value="in_progress">In Progress</option>
            <option value="waiting_customer">Waiting Customer</option>
            <option value="resolved">Resolved</option>
            <option value="closed">Closed</option>
          </Select>
        </Card>
        {error && <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error"><AlertCircle className="h-4 w-4" />{error}</div>}
        {loading ? (
          <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
        ) : items.length === 0 ? (
          <Card className="py-10 text-center text-sm text-text-secondary">No tickets found.</Card>
        ) : (
          <div className="space-y-3">
            {items.map((t) => (
              <Card key={t.id} className="space-y-3 p-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-navy">{t.ticket_number}</span>
                    <span className="text-sm font-medium text-navy">{t.subject}</span>
                    <Badge variant="neutral">{t.priority}</Badge>
                  </div>
                  <Select className="h-9 w-40 text-xs" value={t.status} onChange={(e) => void updateTicket(t.id, { status: e.target.value })}>
                    <option value="open">Open</option>
                    <option value="in_progress">In Progress</option>
                    <option value="waiting_customer">Waiting Customer</option>
                    <option value="resolved">Resolved</option>
                    <option value="closed">Closed</option>
                  </Select>
                </div>
                {t.messages.length > 0 && (
                  <div className="space-y-1.5">
                    {t.messages.map((m) => (
                      <div key={m.id} className={`rounded-xl px-3 py-2 text-xs ${m.is_internal_note ? "bg-warning-soft text-warning" : "bg-surface-muted text-navy"}`}>
                        <strong>{m.is_internal_note ? "[INTERNAL NOTE] " : `${m.author_role}: `}</strong>{m.body}
                      </div>
                    ))}
                  </div>
                )}
                <div className="flex flex-wrap gap-2">
                  <Button
                    size="sm"
                    onClick={() => {
                      const msg = window.prompt("Public reply to customer:");
                      if (msg) void updateTicket(t.id, { reply_body: msg, is_internal_note: false });
                    }}
                  >
                    Reply Publicly
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      const msg = window.prompt("Internal admin-only note:");
                      if (msg) void updateTicket(t.id, { reply_body: msg, is_internal_note: true });
                    }}
                  >
                    Add Internal Note
                  </Button>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
