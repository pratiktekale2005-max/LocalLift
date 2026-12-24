"use client";

import { AlertCircle, CheckCircle2, Loader2, Plus, ShieldAlert, UserX } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { ApiError, customersApi, type Customer } from "@/lib/api";

export default function CustomersPage() {
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [city, setCity] = useState("");
  const [notes, setNotes] = useState("");
  const [consentMarketing, setConsentMarketing] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await customersApi.list({ search: search || undefined });
      setCustomers(res.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load customers.");
    } finally {
      setLoading(false);
    }
  }, [search]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    try {
      await customersApi.create({
        name,
        phone,
        email: email || undefined,
        city: city || undefined,
        notes: notes || undefined,
        consent_marketing: consentMarketing,
      });
      setName("");
      setPhone("");
      setEmail("");
      setCity("");
      setNotes("");
      setConsentMarketing(false);
      setShowForm(false);
      setFeedback("Customer saved with consent timestamp.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save customer.");
    }
  };

  const toggleMarketingConsent = async (customer: Customer) => {
    const next = !customer.marketing_consent_active;
    try {
      await customersApi.recordConsent(customer.id, {
        purpose: "marketing",
        granted: next,
        note: next ? "Granted in dashboard" : "Withdrawn in dashboard",
      });
      setFeedback(next ? "Marketing consent recorded." : "Marketing consent withdrawn.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update consent.");
    }
  };

  const handleAnonymise = async (customer: Customer) => {
    if (!window.confirm(`Anonymise personal details for "${customer.name}"? This cannot be undone.`)) {
      return;
    }
    try {
      await customersApi.anonymise(customer.id);
      setFeedback("Customer personal details anonymised per DPDP request.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to anonymise customer.");
    }
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Customers (CRM)</h1>
          <p className="text-sm text-text-secondary">
            Manage contacts, interaction notes, and explicit marketing consent (DPDP-aligned).
          </p>
        </div>
        <Button onClick={() => setShowForm((prev) => !prev)}>
          <Plus className="h-4 w-4" />
          {showForm ? "Close Form" : "Add Customer"}
        </Button>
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

      {showForm && (
        <Card>
          <form onSubmit={handleCreate} className="grid gap-4 sm:grid-cols-2">
            <Input required placeholder="Customer name *" value={name} onChange={(e) => setName(e.target.value)} />
            <Input required placeholder="Phone number *" value={phone} onChange={(e) => setPhone(e.target.value)} />
            <Input type="email" placeholder="Email (optional)" value={email} onChange={(e) => setEmail(e.target.value)} />
            <Input placeholder="City (optional)" value={city} onChange={(e) => setCity(e.target.value)} />
            <div className="sm:col-span-2">
              <Textarea placeholder="Notes (optional)" value={notes} onChange={(e) => setNotes(e.target.value)} />
            </div>
            <label className="flex items-center gap-2 text-xs text-navy sm:col-span-2">
              <input
                type="checkbox"
                checked={consentMarketing}
                onChange={(e) => setConsentMarketing(e.target.checked)}
              />
              Customer explicitly consented to receive marketing/promotional messages.
            </label>
            <div className="flex gap-2 sm:col-span-2">
              <Button type="submit">Save Customer</Button>
              <Button type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="p-4">
        <Input
          placeholder="Search customers by name, phone, or city..."
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
      </Card>

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : customers.length === 0 ? (
        <Card className="py-12 text-center">
          <p className="text-base font-semibold text-navy">No customers yet</p>
          <p className="mt-1 text-sm text-text-secondary">Add customers manually or receive enquiries from your public storefront.</p>
        </Card>
      ) : (
        <div className="space-y-3">
          {customers.map((customer) => (
            <Card key={customer.id} className="p-4">
              <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm font-semibold text-navy">{customer.name}</h3>
                    <Badge variant={customer.is_anonymised ? "neutral" : "primary"}>
                      {customer.status}
                    </Badge>
                    <Badge variant={customer.marketing_consent_active ? "success" : "warning"}>
                      {customer.marketing_consent_active ? "Marketing Consent: Yes" : "No Marketing Consent"}
                    </Badge>
                  </div>
                  <p className="mt-1 text-xs text-text-secondary">
                    {customer.phone}
                    {customer.city ? ` · ${customer.city}` : ""}
                    {customer.email ? ` · ${customer.email}` : ""}
                    {" · "}Source: {customer.source}
                  </p>
                  {customer.notes && <p className="mt-1 text-xs text-navy">{customer.notes}</p>}
                </div>

                {!customer.is_anonymised && (
                  <div className="flex flex-wrap gap-2">
                    <Button size="sm" variant="outline" onClick={() => void toggleMarketingConsent(customer)}>
                      <ShieldAlert className="h-3.5 w-3.5" />
                      {customer.marketing_consent_active ? "Withdraw Consent" : "Grant Consent"}
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => void handleAnonymise(customer)}>
                      <UserX className="h-3.5 w-3.5 text-error" />
                      Anonymise
                    </Button>
                  </div>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </DashboardShell>
  );
}
