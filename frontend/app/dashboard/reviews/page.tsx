"use client";

import { AlertCircle, CheckCircle2, Flag, Loader2, MessageSquare, Star } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { ApiError } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

function getCsrf() {
  if (typeof document === "undefined") return "";
  const m = document.cookie.match(/(?:^|; )ll_csrf_token=([^;]*)/);
  return m ? decodeURIComponent(m[1]) : "";
}

interface ReviewItem {
  id: string;
  reviewer_name: string;
  rating: number;
  comment: string;
  moderation_status: string;
  owner_response: string | null;
  created_at: string;
}

export default function ReviewsPage() {
  const [reviews, setReviews] = useState<ReviewItem[]>([]);
  const [avg, setAvg] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/reviews`, { credentials: "include", cache: "no-store" });
      if (!res.ok) throw new ApiError(res.status, "LOAD_ERROR", "Unable to load reviews.");
      const json = (await res.json()) as { data: ReviewItem[]; meta: { average_published_rating: number | null } };
      setReviews(json.data);
      setAvg(json.meta.average_published_rating);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load reviews.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRespond = async (id: string) => {
    const reply = window.prompt("Write your reply to this customer review:");
    if (!reply) return;
    await fetch(`${API_BASE}/reviews/${id}/respond`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": getCsrf() },
      body: JSON.stringify({ owner_response: reply }),
    });
    setFeedback("Response saved.");
    await load();
  };

  const handleReport = async (id: string) => {
    const reason = window.prompt("Reason for reporting this review for moderation:");
    if (!reason) return;
    await fetch(`${API_BASE}/reviews/${id}/report`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": getCsrf() },
      body: JSON.stringify({ reason }),
    });
    setFeedback("Review flagged for admin moderation.");
    await load();
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Customer Reviews</h1>
          <p className="text-sm text-text-secondary">
            Verified reviews linked to completed orders. Genuine negative reviews are never auto-rejected.
          </p>
        </div>
        <Badge variant="primary">
          <Star className="h-3.5 w-3.5" />
          Avg Published Rating: {avg !== null ? `${avg} / 5` : "No ratings yet"}
        </Badge>
      </div>

      {error && <div className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error"><AlertCircle className="h-4 w-4" />{error}</div>}
      {feedback && <div className="flex items-center gap-2 rounded-xl border border-success/25 bg-success-soft p-3 text-sm text-success"><CheckCircle2 className="h-4 w-4" />{feedback}</div>}

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : reviews.length === 0 ? (
        <Card className="py-12 text-center text-sm text-text-secondary">
          No customer reviews yet. Request verified feedback after marking an order Completed.
        </Card>
      ) : (
        <div className="space-y-3">
          {reviews.map((r) => (
            <Card key={r.id} className="p-5">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-navy">{r.reviewer_name}</span>
                    <Badge variant="warning">{r.rating} ★</Badge>
                    <Badge variant={r.moderation_status === "published" ? "success" : "neutral"}>{r.moderation_status}</Badge>
                  </div>
                  <p className="mt-2 text-sm text-navy">{r.comment}</p>
                  {r.owner_response && (
                    <p className="mt-2 rounded-xl bg-surface-muted p-3 text-xs text-text-secondary">
                      <strong>Your reply:</strong> {r.owner_response}
                    </p>
                  )}
                </div>
                <div className="flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => void handleRespond(r.id)}>
                    <MessageSquare className="h-3.5 w-3.5" /> Reply
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => void handleReport(r.id)}>
                    <Flag className="h-3.5 w-3.5 text-error" />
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
