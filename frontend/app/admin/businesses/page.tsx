"use client";

import { AlertCircle, CheckCircle2, Loader2 } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { AdminNav } from "@/components/admin/admin-nav";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";
const csrf = () =>
  typeof document === "undefined"
    ? ""
    : decodeURIComponent(document.cookie.match(/(?:^|; )ll_csrf_token=([^;]*)/)?.[1] ?? "");

interface AdminBiz {
  id: string;
  name: string;
  slug: string;
  city: string | null;
  status: "active" | "suspended";
  is_public: boolean;
  created_at: string;
}

export default function AdminBusinessesPage() {
  const [items, setItems] = useState<AdminBiz[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/admin/businesses`, { credentials: "include", cache: "no-store" });
      if (!res.ok) throw new Error("Access denied or unable to load businesses.");
      const json = (await res.json()) as { data: AdminBiz[] };
      setItems(json.data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load businesses.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const toggleStatus = async (biz: AdminBiz) => {
    const next = biz.status === "active" ? "suspended" : "active";
    if (!window.confirm(`${next === "suspended" ? "Suspend" : "Activate"} "${biz.name}"?`)) return;
    setFeedback(null);
    const res = await fetch(`${API_BASE}/admin/businesses/${biz.id}/status`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() },
      body: JSON.stringify({ status: next }),
    });
    if (!res.ok) {
      setError("Failed to update business status.");
      return;
    }
    setFeedback(`Updated "${biz.name}" to ${next}.`);
    await load();
  };

  const filtered = items.filter(
    (b) =>
      b.name.toLowerCase().includes(search.toLowerCase()) ||
      b.slug.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="min-h-screen bg-surface-muted px-4 py-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <AdminNav />
        <Card>
          <h1 className="text-2xl font-bold text-navy">Registered Businesses</h1>
          <Input className="mt-4 max-w-sm" placeholder="Search name or slug..." value={search} onChange={(e) => setSearch(e.target.value)} />
        </Card>
        {error && <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error"><AlertCircle className="h-4 w-4" />{error}</div>}
        {feedback && <div className="flex items-center gap-2 rounded-xl border border-success/25 bg-success-soft p-3 text-sm text-success"><CheckCircle2 className="h-4 w-4" />{feedback}</div>}
        {loading ? (
          <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
        ) : (
          <Card className="overflow-x-auto p-0">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-border-subtle bg-surface-muted text-xs text-text-secondary">
                <tr>
                  <th className="px-4 py-3">Business</th>
                  <th className="px-4 py-3">City</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border-subtle">
                {filtered.length === 0 ? (
                  <tr><td colSpan={4} className="px-4 py-8 text-center text-text-secondary">No businesses found.</td></tr>
                ) : (
                  filtered.map((b) => (
                    <tr key={b.id}>
                      <td className="px-4 py-3"><p className="font-semibold text-navy">{b.name}</p><p className="text-xs text-text-secondary">/store/{b.slug}</p></td>
                      <td className="px-4 py-3 text-text-secondary">{b.city ?? "—"}</td>
                      <td className="px-4 py-3"><Badge variant={b.status === "active" ? "success" : "warning"}>{b.status}</Badge></td>
                      <td className="px-4 py-3">
                        <Button size="sm" variant="outline" onClick={() => void toggleStatus(b)}>
                          {b.status === "active" ? "Suspend" : "Activate"}
                        </Button>
                      </td>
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
