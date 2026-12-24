"use client";

import { AlertCircle, CheckCircle2, Download, Loader2, Plus, XCircle } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { ApiError } from "@/lib/api";
import { invoicesApi, type InvoiceRecord, type InvoiceSummary } from "@/lib/api-phase5";

export default function InvoicesPage() {
  const [invoices, setInvoices] = useState<InvoiceRecord[]>([]);
  const [summary, setSummary] = useState<InvoiceSummary | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const [customerName, setCustomerName] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");
  const [customerEmail, setCustomerEmail] = useState("");
  const [itemDesc, setItemDesc] = useState("");
  const [itemQty, setItemQty] = useState("1");
  const [itemPrice, setItemPrice] = useState("");
  const [discount, setDiscount] = useState("0");
  const [taxEnabled, setTaxEnabled] = useState(false);
  const [taxRate, setTaxRate] = useState("18");
  const [invStatus, setInvStatus] = useState<"draft" | "unpaid">("unpaid");
  const [dueDate, setDueDate] = useState("");
  const [notes, setNotes] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, listRes] = await Promise.all([
        invoicesApi.summary(),
        invoicesApi.list(search || undefined, statusFilter || undefined),
      ]);
      setSummary(sumRes.data);
      setInvoices(listRes.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load invoices.");
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      const res = await invoicesApi.create({
        customer_name: customerName,
        customer_phone: customerPhone || undefined,
        customer_email: customerEmail || undefined,
        status: invStatus,
        due_date: dueDate || undefined,
        discount_amount: Number(discount) || 0,
        tax_enabled: taxEnabled,
        tax_label: "GST",
        tax_rate_percent: taxEnabled ? Number(taxRate) || 0 : 0,
        notes: notes || undefined,
        items: [{ description: itemDesc, quantity: Math.max(1, Number(itemQty) || 1), unit_price: Number(itemPrice) || 0 }],
      });
      setCustomerName("");
      setItemDesc("");
      setItemPrice("");
      setShowForm(false);
      setFeedback(`Invoice ${res.data.invoice_number} created (total ₹${res.data.total_amount}).`);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create invoice.");
    }
  };

  const handleRecordPayment = async (inv: InvoiceRecord) => {
    const val = window.prompt(`Record payment amount (Balance due: ₹${inv.amount_due}):`, inv.amount_due);
    if (!val) return;
    const amt = Number(val);
    if (Number.isNaN(amt) || amt <= 0) return;
    try {
      await invoicesApi.recordPayment(inv.id, { amount: amt, method: "cash" });
      setFeedback("Payment recorded.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Payment recording failed.");
    }
  };

  const handleCancel = async (inv: InvoiceRecord) => {
    if (!window.confirm(`Cancel invoice ${inv.invoice_number}?`)) return;
    await invoicesApi.cancel(inv.id);
    setFeedback("Invoice cancelled.");
    await load();
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Business Invoices</h1>
          <p className="text-sm text-text-secondary">
            Customer invoices for your business (separate from your LocalLift subscription billing).
          </p>
        </div>
        <Button onClick={() => setShowForm((p) => !p)}>
          <Plus className="h-4 w-4" />
          {showForm ? "Close Form" : "Create Invoice"}
        </Button>
      </div>

      <div className="rounded-2xl border border-warning/30 bg-warning-soft px-4 py-2.5 text-xs text-warning">
        Note: Tax/GST is never auto-applied. Configure tax explicitly when applicable and verify statutory compliance with a professional.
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

      {summary && (
        <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
          <Card className="p-4"><p className="text-xs text-text-secondary">Total Invoices</p><p className="mt-1 text-2xl font-bold text-navy">{summary.total_invoices}</p><p className="text-[11px] text-text-secondary">{summary.paid_invoices} paid · {summary.overdue_invoices} overdue</p></Card>
          <Card className="p-4"><p className="text-xs text-text-secondary">Total Invoiced</p><p className="mt-1 text-2xl font-bold text-navy">₹{summary.total_invoiced}</p></Card>
          <Card className="p-4"><p className="text-xs text-text-secondary">Total Received</p><p className="mt-1 text-2xl font-bold text-success">₹{summary.total_received}</p></Card>
          <Card className="p-4"><p className="text-xs text-text-secondary">Outstanding</p><p className="mt-1 text-2xl font-bold text-warning">₹{summary.outstanding_amount}</p></Card>
        </div>
      )}

      {showForm && (
        <Card>
          <form onSubmit={handleCreate} className="grid gap-3 sm:grid-cols-2">
            <Input required placeholder="Customer name *" value={customerName} onChange={(e) => setCustomerName(e.target.value)} />
            <Input placeholder="Customer phone" value={customerPhone} onChange={(e) => setCustomerPhone(e.target.value)} />
            <Input type="email" placeholder="Customer email (optional)" value={customerEmail} onChange={(e) => setCustomerEmail(e.target.value)} />
            <Input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} />
            <Input required placeholder="Item / service description *" value={itemDesc} onChange={(e) => setItemDesc(e.target.value)} />
            <div className="grid grid-cols-3 gap-2">
              <Input required type="number" min="1" placeholder="Qty" value={itemQty} onChange={(e) => setItemQty(e.target.value)} />
              <Input required type="number" min="0" step="0.01" placeholder="Price ₹" value={itemPrice} onChange={(e) => setItemPrice(e.target.value)} />
              <Input type="number" min="0" step="0.01" placeholder="Disc ₹" value={discount} onChange={(e) => setDiscount(e.target.value)} />
            </div>
            <div className="flex flex-wrap items-center gap-3 text-sm text-navy">
              <label className="inline-flex items-center gap-2">
                <input type="checkbox" checked={taxEnabled} onChange={(e) => setTaxEnabled(e.target.checked)} />
                Apply tax (%)
              </label>
              {taxEnabled && (
                <Input type="number" min="0" max="100" step="0.01" className="w-24" value={taxRate} onChange={(e) => setTaxRate(e.target.value)} />
              )}
            </div>
            <Select value={invStatus} onChange={(e) => setInvStatus(e.target.value as "draft" | "unpaid")}>
              <option value="unpaid">Issue as Unpaid</option>
              <option value="draft">Save as Draft</option>
            </Select>
            <div className="sm:col-span-2">
              <Textarea placeholder="Notes / terms (optional)" value={notes} onChange={(e) => setNotes(e.target.value)} />
            </div>
            <div className="sm:col-span-2"><Button type="submit">Create Invoice</Button></div>
          </form>
        </Card>
      )}

      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-3">
          <Input className="sm:col-span-2" placeholder="Search invoice # or customer..." value={search} onChange={(e) => setSearch(e.target.value)} />
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All statuses</option>
            <option value="draft">Draft</option>
            <option value="unpaid">Unpaid</option>
            <option value="partially_paid">Partially Paid</option>
            <option value="paid">Paid</option>
            <option value="overdue">Overdue</option>
            <option value="cancelled">Cancelled</option>
          </Select>
        </div>
      </Card>

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : invoices.length === 0 ? (
        <Card className="py-12 text-center text-sm text-text-secondary">No invoices created yet.</Card>
      ) : (
        <div className="space-y-3">
          {invoices.map((inv) => (
            <Card key={inv.id} className="p-5">
              <div className="flex flex-col justify-between gap-3 md:flex-row md:items-center">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-navy">{inv.invoice_number}</span>
                    <Badge variant={inv.status === "paid" ? "success" : inv.status === "cancelled" ? "neutral" : "warning"}>
                      {inv.status.replaceAll("_", " ")}
                    </Badge>
                    <span className="text-sm font-bold text-primary">₹{inv.total_amount}</span>
                  </div>
                  <p className="mt-1 text-xs text-text-secondary">
                    {inv.customer_name} · Paid ₹{inv.amount_paid} · Due ₹{inv.amount_due}
                  </p>
                </div>
                <div className="flex flex-wrap gap-2">
                  <a
                    href={invoicesApi.pdfUrl(inv.id)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3 text-xs font-medium text-navy hover:bg-surface-muted"
                  >
                    <Download className="h-3.5 w-3.5 text-primary" /> PDF
                  </a>
                  {inv.status !== "paid" && inv.status !== "cancelled" && (
                    <Button size="sm" onClick={() => void handleRecordPayment(inv)}>Record Payment</Button>
                  )}
                  {inv.status !== "cancelled" && (
                    <Button size="sm" variant="ghost" onClick={() => void handleCancel(inv)}>
                      <XCircle className="h-3.5 w-3.5 text-error" />
                    </Button>
                  )}
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </DashboardShell>
  );
}
