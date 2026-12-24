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

interface AdminReview {
  id: string;
  reviewer_name: string;
  rating: number;
  comment: string;
  moderation_status: string;
  report_reason: string | null;
}

export default function AdminReviewsPage() {
  const [items, setItems] = useState<AdminReview[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = statusFilter ? `?status=${statusFilter}` : "";
      const res = await fetch(`${API_BASE}/admin/reviews${qs}`, { credentials: "include", cache: "no-store" });
      if (!res.ok) throw new Error("Access denied or unable to load reviews.");
      const json = (await res.json()) as { data: AdminReview[] };
      setItems(json.data);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load reviews.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const moderate = async (id: string, moderation_status: "published" | "rejected") => {
    await fetch(`${API_BASE}/admin/reviews/${id}`, {
      method: "PATCH",
      credentials: "include",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf() },
      body: JSON.stringify({ moderation_status }),
    });
    await load();
  };

  return (
    <div className="min-h-screen bg-surface-muted px-4 py-8">
      <div className="mx-auto max-w-5xl space-y-6">
        <AdminNav />
        <Card className="flex flex-wrap items-center justify-between gap-3">
          <h1 className="text-2xl font-bold text-navy">Review Moderation</h1>
          <Select className="w-44" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All statuses</option>
            <option value="pending">Pending</option>
            <option value="reported">Reported</option>
            <option value="published">Published</option>
            <option value="rejected">Rejected</option>
          </Select>
        </Card>
        {error && <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error"><AlertCircle className="h-4 w-4" />{error}</div>}
        {loading ? (
          <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
        ) : items.length === 0 ? (
          <Card className="py-10 text-center text-sm text-text-secondary">No reviews in this queue.</Card>
        ) : (
          <div className="space-y-3">
            {items.map((r) => (
              <Card key={r.id} className="p-5">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-navy">{r.reviewer_name}</span>
                      <Badge variant="warning">{r.rating} ★</Badge>
                      <Badge variant={r.moderation_status === "published" ? "success" : "neutral"}>{r.moderation_status}</Badge>
                    </div>
                    <p className="mt-2 text-sm text-navy">{r.comment}</p>
                    {r.report_reason && <p className="mt-1 text-xs text-error">Reported: {r.report_reason}</p>}
                  </div>
                  <div className="flex gap-2">
                    <Button size="sm" onClick={() => void moderate(r.id, "published")}>Publish</Button>
                    <Button size="sm" variant="outline" onClick={() => void moderate(r.id, "rejected")}>Reject</Button>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
