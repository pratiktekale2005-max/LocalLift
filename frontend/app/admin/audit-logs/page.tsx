"use client";

import { AlertCircle, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";

import { AdminNav } from "@/components/admin/admin-nav";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

interface AuditItem {
  id: string;
  action: string;
  entity_type: string;
  business_id: string | null;
  created_at: string;
}

export default function AdminAuditLogsPage() {
  const [items, setItems] = useState<AuditItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/admin/audit-logs`, { credentials: "include", cache: "no-store" })
      .then((res) => {
        if (!res.ok) throw new Error("Access denied or unable to load audit logs.");
        return res.json();
      })
      .then((json: { data: AuditItem[] }) => setItems(json.data))
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load audit logs."))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen bg-surface-muted px-4 py-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <AdminNav />
        <Card>
          <h1 className="text-2xl font-bold text-navy">Security &amp; Admin Audit Logs</h1>
          <p className="text-sm text-text-secondary">Recent authentication, business, billing, review, and admin actions.</p>
        </Card>
        {error && <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error"><AlertCircle className="h-4 w-4" />{error}</div>}
        {loading ? (
          <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
        ) : (
          <Card className="overflow-x-auto p-0">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-border-subtle bg-surface-muted text-text-secondary">
                <tr>
                  <th className="px-4 py-3">Timestamp (UTC)</th>
                  <th className="px-4 py-3">Action</th>
                  <th className="px-4 py-3">Entity</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {items.length === 0 ? (
                  <tr><td colSpan={3} className="px-4 py-8 text-center text-text-secondary">No audit events recorded yet.</td></tr>
                ) : (
                  items.map((a) => (
                    <tr key={a.id}>
                      <td className="px-4 py-2.5 text-text-secondary">{a.created_at}</td>
                      <td className="px-4 py-2.5"><Badge variant="primary">{a.action}</Badge></td>
                      <td className="px-4 py-2.5 text-navy">{a.entity_type}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </Card>
        )}
      </div>
    </div>
  );
}
