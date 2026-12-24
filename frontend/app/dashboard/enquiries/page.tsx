"use client";

import { AlertCircle, CheckCircle2, Loader2, MessageCircle, ShoppingCart } from "lucide-react";
import { useCallback, useEffect, useState } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select } from "@/components/ui/input";
import { ApiError, enquiriesApi, type Enquiry } from "@/lib/api";
import { buildWhatsAppLink } from "@/lib/whatsapp";

export default function EnquiriesPage() {
  const [enquiries, setEnquiries] = useState<Enquiry[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await enquiriesApi.list({
        search: search || undefined,
        status: statusFilter || undefined,
      });
      setEnquiries(res.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load enquiries.");
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleStatusChange = async (id: string, status: string) => {
    setError(null);
    try {
      await enquiriesApi.update(id, { status });
      setFeedback("Enquiry status updated.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update enquiry.");
    }
  };

  const handleConvert = async (id: string) => {
    setError(null);
    try {
      const order = await enquiriesApi.convertToOrder(id);
      setFeedback(`Converted to order ${order.order_number}.`);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not convert enquiry.");
    }
  };

  return (
    <DashboardShell>
      <div>
        <h1 className="text-2xl font-bold text-navy">Enquiries</h1>
        <p className="text-sm text-text-secondary">
          Track storefront enquiries, follow up on WhatsApp, and convert leads into orders.
        </p>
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

      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <Input
            className="sm:col-span-2"
            placeholder="Search by customer name, phone, or message..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All statuses</option>
            <option value="new">New</option>
            <option value="contacted">Contacted</option>
            <option value="converted">Converted</option>
            <option value="closed">Closed</option>
          </Select>
        </div>
      </Card>

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : enquiries.length === 0 ? (
        <Card className="py-12 text-center">
          <p className="text-base font-semibold text-navy">No enquiries yet</p>
          <p className="mt-1 text-sm text-text-secondary">Share your storefront link so customers can send enquiries directly.</p>
        </Card>
      ) : (
        <div className="space-y-3">
          {enquiries.map((eq) => {
            const waUrl = buildWhatsAppLink(
              eq.phone,
              `Hello ${eq.name}, thank you for your enquiry${eq.subject ? ` regarding ${eq.subject}` : ""}. How can we help you?`
            );
            return (
              <Card key={eq.id} className="p-5">
                <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h3 className="text-sm font-semibold text-navy">{eq.name}</h3>
                      <Badge variant={eq.status === "new" ? "warning" : eq.status === "converted" ? "success" : "neutral"}>
                        {eq.status}
                      </Badge>
                    </div>
                    <p className="text-xs text-text-secondary">
                      {eq.phone}
                      {eq.email ? ` · ${eq.email}` : ""}
                      {eq.subject ? ` · ${eq.subject}` : ""}
                    </p>
                    <p className="pt-1 text-sm text-navy">{eq.message}</p>
                  </div>

                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    <Select
                      className="h-9 w-36 text-xs"
                      value={eq.status}
                      onChange={(e) => void handleStatusChange(eq.id, e.target.value)}
                    >
                      <option value="new">New</option>
                      <option value="contacted">Contacted</option>
                      <option value="converted">Converted</option>
                      <option value="closed">Closed</option>
                    </Select>
                    {waUrl && (
                      <a
                        href={waUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-success/30 bg-success-soft px-3 text-xs font-semibold text-success"
                      >
                        <MessageCircle className="h-3.5 w-3.5" />
                        WhatsApp
                      </a>
                    )}
                    {!eq.converted_order_id && (
                      <Button size="sm" onClick={() => void handleConvert(eq.id)}>
                        <ShoppingCart className="h-3.5 w-3.5" />
                        Convert to Order
                      </Button>
                    )}
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </DashboardShell>
  );
}
