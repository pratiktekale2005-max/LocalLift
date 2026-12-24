"use client";

import Link from "next/link";
import { AlertCircle, CheckCircle2, Copy, Download, Eye, ExternalLink, Loader2, QrCode } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { useAuth } from "@/hooks/use-auth";
import { ApiError } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

function getCsrf() {
  if (typeof document === "undefined") return "";
  const m = document.cookie.match(/(?:^|; )ll_csrf_token=([^;]*)/);
  return m ? decodeURIComponent(m[1]) : "";
}

const THEMES = [
  { id: "retail", label: "General Retail", color: "#2455D6" },
  { id: "grocery", label: "Kirana & Grocery", color: "#15803D" },
  { id: "clothing", label: "Clothing & Fashion", color: "#7C3AED" },
  { id: "food", label: "Home Food & Bakery", color: "#C2410C" },
  { id: "masala", label: "Spices & Masala", color: "#B45309" },
  { id: "services", label: "Services & Salon", color: "#0F766E" },
];

interface VisitorStats {
  total_visits: number;
  unique_visitors: number;
  whatsapp_clicks: number;
  enquiry_submissions: number;
  conversion_rate: number;
  privacy_note: string;
}

export default function StorefrontBuilderPage() {
  const { memberships } = useAuth();
  const activeBiz = memberships[0] ?? null;
  const isOwner = activeBiz?.role === "owner";

  const [theme, setTheme] = useState("retail");
  const [headline, setHeadline] = useState("");
  const [aboutSection, setAboutSection] = useState("");
  const [primaryColor, setPrimaryColor] = useState("#2455D6");
  const [seoTitle, setSeoTitle] = useState("");
  const [seoDescription, setSeoDescription] = useState("");
  const [showPrices, setShowPrices] = useState(true);
  const [showAddress, setShowAddress] = useState(true);
  const [enableEnquiries, setEnableEnquiries] = useState(true);
  const [hasDraft, setHasDraft] = useState(false);
  const [stats, setStats] = useState<VisitorStats | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    Promise.all([
      fetch(`${API_BASE}/storefront/settings`, { credentials: "include", cache: "no-store" }).then((r) => r.json()),
      fetch(`${API_BASE}/storefront/analytics?days=30`, { credentials: "include", cache: "no-store" }).then((r) => (r.ok ? r.json() : null)),
    ])
      .then(([sJson, aJson]) => {
        const s = sJson.data;
        const src = s.draft_config ? { ...s, ...s.draft_config } : s;
        setHasDraft(Boolean(s.draft_config));
        setTheme(src.theme ?? "retail");
        setHeadline(src.headline ?? "");
        setAboutSection(src.about_section ?? "");
        setPrimaryColor(src.primary_color ?? "#2455D6");
        setSeoTitle(src.seo_title ?? "");
        setSeoDescription(src.seo_description ?? "");
        setShowPrices(src.show_prices ?? true);
        setShowAddress(src.show_address ?? true);
        setEnableEnquiries(src.enable_enquiries ?? true);
        if (aJson?.data) setStats(aJson.data);
      })
      .catch(() => setError("Failed to load storefront settings."))
      .finally(() => setLoading(false));
  }, []);

  const handleSaveDraft = async (e: FormEvent) => {
    e.preventDefault();
    if (!isOwner) return;
    setSaving(true);
    setError(null);
    setFeedback(null);
    try {
      const res = await fetch(`${API_BASE}/storefront/draft`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json", "X-CSRF-Token": getCsrf() },
        body: JSON.stringify({
          theme,
          headline,
          about_section: aboutSection,
          primary_color: primaryColor,
          show_prices: showPrices,
          show_address: showAddress,
          enable_enquiries: enableEnquiries,
          seo_title: seoTitle,
          seo_description: seoDescription,
        }),
      });
      if (!res.ok) throw new ApiError(res.status, "DRAFT_ERROR", "Could not save draft.");
      setHasDraft(true);
      setFeedback("Draft saved safely — unpublished changes are NOT visible publicly yet.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save draft.");
    } finally {
      setSaving(false);
    }
  };

  const handlePublish = async () => {
    if (!isOwner) return;
    setSaving(true);
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/storefront/publish`, {
        method: "POST",
        credentials: "include",
        headers: { "X-CSRF-Token": getCsrf() },
      });
      if (!res.ok) throw new Error("Publish failed");
      setHasDraft(false);
      setFeedback("Storefront published live!");
    } catch {
      setError("Failed to publish storefront.");
    } finally {
      setSaving(false);
    }
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Advanced Storefront Builder</h1>
          <p className="text-sm text-text-secondary">
            Pick a mobile-first theme, save draft previews, publish live, and download your QR code.
          </p>
        </div>
        {activeBiz && (
          <div className="flex flex-wrap gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={async () => {
                await navigator.clipboard.writeText(`${window.location.origin}/store/${activeBiz.business_slug}`);
                setFeedback("Storefront URL copied!");
              }}
            >
              <Copy className="h-3.5 w-3.5" /> Copy Link
            </Button>
            <a
              href={`${API_BASE}/storefront/qr`}
              className="inline-flex h-9 items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-3 text-xs font-medium text-navy hover:bg-surface-muted"
            >
              <QrCode className="h-3.5 w-3.5 text-primary" /> Download QR
            </a>
            <Link
              href={`/store/${activeBiz.business_slug}`}
              target="_blank"
              className="inline-flex h-9 items-center gap-1.5 rounded-xl bg-primary px-3.5 text-xs font-semibold text-white"
            >
              <ExternalLink className="h-3.5 w-3.5" /> Live Store
            </Link>
          </div>
        )}
      </div>

      {hasDraft && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-warning/30 bg-warning-soft px-4 py-3 text-xs text-warning">
          <span>You have unpublished draft changes (hidden from public visitors).</span>
          {isOwner && (
            <Button size="sm" onClick={() => void handlePublish()} disabled={saving}>
              Publish Changes Live
            </Button>
          )}
        </div>
      )}

      {error && <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error"><AlertCircle className="h-4 w-4" />{error}</div>}
      {feedback && <div className="flex items-center gap-2 rounded-xl border border-success/25 bg-success-soft p-3 text-sm text-success"><CheckCircle2 className="h-4 w-4" />{feedback}</div>}

      {stats && (
        <Card className="p-4">
          <div className="flex items-center gap-2 text-xs font-semibold text-navy">
            <Eye className="h-4 w-4 text-primary" /> Last 30 Days Visitor Analytics
          </div>
          <div className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-5">
            <div className="rounded-xl bg-surface-muted p-3"><p className="text-[11px] text-text-secondary">Visits</p><p className="text-lg font-bold text-navy">{stats.total_visits}</p></div>
            <div className="rounded-xl bg-surface-muted p-3"><p className="text-[11px] text-text-secondary">Unique</p><p className="text-lg font-bold text-navy">{stats.unique_visitors}</p></div>
            <div className="rounded-xl bg-surface-muted p-3"><p className="text-[11px] text-text-secondary">WhatsApp Clicks</p><p className="text-lg font-bold text-success">{stats.whatsapp_clicks}</p></div>
            <div className="rounded-xl bg-surface-muted p-3"><p className="text-[11px] text-text-secondary">Enquiries</p><p className="text-lg font-bold text-primary">{stats.enquiry_submissions}</p></div>
            <div className="rounded-xl bg-surface-muted p-3"><p className="text-[11px] text-text-secondary">Conversion</p><p className="text-lg font-bold text-navy">{stats.conversion_rate}%</p></div>
          </div>
          <p className="mt-2 text-[11px] text-text-secondary">{stats.privacy_note}</p>
        </Card>
      )}

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          <Card className="lg:col-span-2">
            <form onSubmit={handleSaveDraft} className="space-y-4">
              <div>
                <p className="mb-2 text-xs font-semibold text-navy">Choose Storefront Theme</p>
                <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
                  {THEMES.map((th) => (
                    <button
                      key={th.id}
                      type="button"
                      disabled={!isOwner}
                      onClick={() => {
                        setTheme(th.id);
                        setPrimaryColor(th.color);
                      }}
                      className={`flex items-center gap-2 rounded-xl border p-2.5 text-left text-xs font-medium cursor-pointer ${
                        theme === th.id ? "border-primary bg-primary-soft text-primary" : "border-border-subtle bg-white text-navy"
                      }`}
                    >
                      <span className="h-4 w-4 rounded-full shrink-0" style={{ backgroundColor: th.color }} />
                      {th.label}
                    </button>
                  ))}
                </div>
              </div>

              <Input disabled={!isOwner} placeholder="Storefront headline" value={headline} onChange={(e) => setHeadline(e.target.value)} />
              <Textarea disabled={!isOwner} placeholder="About your business..." value={aboutSection} onChange={(e) => setAboutSection(e.target.value)} />

              <div className="grid gap-3 sm:grid-cols-2">
                <Input disabled={!isOwner} placeholder="SEO Title" value={seoTitle} onChange={(e) => setSeoTitle(e.target.value)} />
                <Input disabled={!isOwner} placeholder="SEO Description" value={seoDescription} onChange={(e) => setSeoDescription(e.target.value)} />
              </div>

              <div className="flex flex-wrap gap-4 text-xs text-navy">
                <label className="inline-flex items-center gap-1.5"><input type="checkbox" disabled={!isOwner} checked={showPrices} onChange={(e) => setShowPrices(e.target.checked)} /> Show prices</label>
                <label className="inline-flex items-center gap-1.5"><input type="checkbox" disabled={!isOwner} checked={showAddress} onChange={(e) => setShowAddress(e.target.checked)} /> Show address</label>
                <label className="inline-flex items-center gap-1.5"><input type="checkbox" disabled={!isOwner} checked={enableEnquiries} onChange={(e) => setEnableEnquiries(e.target.checked)} /> Accept enquiries</label>
              </div>

              {isOwner && (
                <div className="flex flex-wrap gap-2">
                  <Button type="submit" variant="outline" disabled={saving}>Save Draft Preview</Button>
                  <Button type="button" onClick={() => void handlePublish()} disabled={saving}>Publish Live</Button>
                </div>
              )}
            </form>
          </Card>

          <Card>
            <div className="mb-3 flex items-center justify-between">
              <span className="text-xs font-semibold text-navy">Live Draft Preview</span>
              <Badge variant="primary">{theme}</Badge>
            </div>
            <div className="overflow-hidden rounded-2xl border border-border-subtle">
              <div className="h-3" style={{ backgroundColor: primaryColor }} />
              <div className="bg-white p-4">
                <p className="text-base font-bold text-navy">{activeBiz?.business_name ?? "Your Business"}</p>
                <p className="mt-1 text-xs text-text-secondary">{headline || "Your storefront headline appears here."}</p>
                {aboutSection && <p className="mt-2 text-[11px] text-navy">{aboutSection}</p>}
                <div className="mt-3 flex gap-2">
                  <span className="rounded-lg px-2.5 py-1 text-[10px] font-semibold text-white" style={{ backgroundColor: primaryColor }}>
                    Browse Products
                  </span>
                  <span className="rounded-lg bg-green-600 px-2.5 py-1 text-[10px] font-semibold text-white">
                    WhatsApp
                  </span>
                </div>
              </div>
            </div>
            <a
              href={`${API_BASE}/storefront/qr`}
              className="mt-4 inline-flex h-10 w-full items-center justify-center gap-2 rounded-xl border border-border-subtle text-xs font-medium text-navy hover:bg-surface-muted"
            >
              <Download className="h-3.5 w-3.5 text-primary" /> Download Storefront QR (SVG)
            </a>
          </Card>
        </div>
      )}
    </DashboardShell>
  );
}
