"use client";

import { AlertCircle, CheckCircle2, HelpCircle, Loader2, Plus } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

function getCsrf() {
  if (typeof document === "undefined") return "";
  const m = document.cookie.match(/(?:^|; )ll_csrf_token=([^;]*)/);
  return m ? decodeURIComponent(m[1]) : "";
}

interface Ticket {
  id: string;
  ticket_number: string;
  subject: string;
  description: string;
  category: string;
  priority: string;
  status: string;
  messages: Array<{ id: string; author_role: string; body: string; created_at: string }>;
}

export default function SupportPage() {
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("technical");
  const [priority, setPriority] = useState("normal");
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/support/tickets`, { credentials: "include", cache: "no-store" });
      if (!res.ok) throw new Error("Failed");
      const json = (await res.json()) as { data: Ticket[] };
      setTickets(json.data);
    } catch {
      setError("Could not load support tickets.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    const res = await fetch(`${API_BASE}/support/tickets`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": getCsrf() },
      body: JSON.stringify({ subject, description, category, priority }),
    });
    if (!res.ok) {
      setError("Could not submit ticket.");
      return;
    }
    setSubject("");
    setDescription("");
    setShowForm(false);
    setFeedback("Support ticket created.");
    await load();
  };

  const handleReply = async (id: string) => {
    const body = window.prompt("Type your reply:");
    if (!body) return;
    await fetch(`${API_BASE}/support/tickets/${id}/replies`, {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json", "X-CSRF-Token": getCsrf() },
      body: JSON.stringify({ body }),
    });
    await load();
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-bold text-navy">
            <HelpCircle className="h-6 w-6 text-primary" />
            Support Tickets
          </h1>
          <p className="text-sm text-text-secondary">Ask the LocalLift team for help with your storefront, products, or billing.</p>
        </div>
        <Button onClick={() => setShowForm((p) => !p)}>
          <Plus className="h-4 w-4" />
          {showForm ? "Close" : "New Ticket"}
        </Button>
      </div>

      {error && <div className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error"><AlertCircle className="h-4 w-4" />{error}</div>}
      {feedback && <div className="flex items-center gap-2 rounded-xl border border-success/25 bg-success-soft p-3 text-sm text-success"><CheckCircle2 className="h-4 w-4" />{feedback}</div>}

      {showForm && (
        <Card>
          <form onSubmit={handleCreate} className="grid gap-3 sm:grid-cols-2">
            <div className="sm:col-span-2"><Input required placeholder="Subject *" value={subject} onChange={(e) => setSubject(e.target.value)} /></div>
            <Select value={category} onChange={(e) => setCategory(e.target.value)}>
              <option value="storefront">Storefront</option>
              <option value="products">Products</option>
              <option value="orders">Orders</option>
              <option value="billing">Billing</option>
              <option value="technical">Technical</option>
              <option value="other">Other</option>
            </Select>
            <Select value={priority} onChange={(e) => setPriority(e.target.value)}>
              <option value="low">Low</option>
              <option value="normal">Normal</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </Select>
            <div className="sm:col-span-2"><Textarea required placeholder="Describe your issue *" value={description} onChange={(e) => setDescription(e.target.value)} /></div>
            <div><Button type="submit">Submit Ticket</Button></div>
          </form>
        </Card>
      )}

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : tickets.length === 0 ? (
        <Card className="py-12 text-center text-sm text-text-secondary">No support tickets yet.</Card>
      ) : (
        <div className="space-y-3">
          {tickets.map((t) => (
            <Card key={t.id} className="p-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <span className="font-bold text-navy">{t.ticket_number}</span>
                  <span className="text-sm font-medium text-navy">{t.subject}</span>
                </div>
                <div className="flex gap-2">
                  <Badge variant="neutral">{t.priority}</Badge>
                  <Badge variant={t.status === "closed" || t.status === "resolved" ? "success" : "primary"}>{t.status.replaceAll("_", " ")}</Badge>
                </div>
              </div>
              <p className="mt-2 text-xs text-text-secondary">{t.description}</p>
              {t.messages.length > 0 && (
                <div className="mt-3 space-y-2 border-t border-border-subtle pt-3">
                  {t.messages.map((m) => (
                    <div key={m.id} className="rounded-xl bg-surface-muted px-3 py-2 text-xs text-navy">
                      <span className="font-semibold uppercase text-primary">{m.author_role}: </span>{m.body}
                    </div>
                  ))}
                </div>
              )}
              {t.status !== "closed" && (
                <div className="mt-3 flex gap-2">
                  <Button size="sm" variant="outline" onClick={() => void handleReply(t.id)}>Reply</Button>
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={async () => {
                      await fetch(`${API_BASE}/support/tickets/${t.id}/close`, {
                        method: "POST",
                        credentials: "include",
                        headers: { "X-CSRF-Token": getCsrf() },
                      });
                      await load();
                    }}
                  >
                    Close Ticket
                  </Button>
                </div>
              )}
            </Card>
          ))}
        </div>
      )}
    </DashboardShell>
  );
}
