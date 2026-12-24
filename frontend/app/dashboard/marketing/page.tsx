"use client";

import { AlertCircle, Calendar, CheckCircle2, Copy, Loader2, Megaphone, Trash2 } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { useLanguage } from "@/hooks/use-language";
import { ApiError, productsApi, type Product } from "@/lib/api";
import { aiApi, type AIDraft, type FestivalEntry } from "@/lib/api-phase4";

export default function MarketingPage() {
  const { locale } = useLanguage();
  const [products, setProducts] = useState<Product[]>([]);
  const [drafts, setDrafts] = useState<AIDraft[]>([]);
  const [festivals, setFestivals] = useState<FestivalEntry[]>([]);
  const [contentType, setContentType] = useState("whatsapp_message");
  const [platform, setPlatform] = useState("whatsapp");
  const [tone, setTone] = useState("friendly");
  const [language, setLanguage] = useState<"en" | "mr" | "hi">(locale);
  const [productId, setProductId] = useState("");
  const [extra, setExtra] = useState("");
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = useCallback(async () => {
    try {
      const [pRes, dRes, fRes] = await Promise.all([
        productsApi.list({ status: "active", page_size: 50 }),
        aiApi.listDrafts(),
        aiApi.listFestivals(),
      ]);
      setProducts(pRes.data);
      setDrafts(dRes.data);
      setFestivals(fRes.data);
    } catch {
      // Non-fatal partial load
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  useEffect(() => {
    setLanguage(locale);
  }, [locale]);

  const handleGenerate = async (e: FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    setError(null);
    setFeedback(null);
    try {
      await aiApi.generateMarketing({
        content_type: contentType,
        platform,
        tone,
        language,
        product_id: productId || null,
        extra_instructions: extra || undefined,
      });
      setExtra("");
      setFeedback("Draft generated and saved below. Review & edit before sharing.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to generate content.");
    } finally {
      setGenerating(false);
    }
  };

  const handleDelete = async (id: string) => {
    await aiApi.deleteDraft(id);
    await load();
  };

  const copyText = async (text: string) => {
    await navigator.clipboard.writeText(text);
    setFeedback("Copied draft to clipboard!");
  };

  return (
    <DashboardShell>
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-navy">
          <Megaphone className="h-6 w-6 text-primary" />
          Marketing Studio &amp; Festival Calendar
        </h1>
        <p className="text-sm text-text-secondary">
          Generate editable Marathi, Hindi, and English drafts — nothing is auto-published.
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

      <Card>
        <h2 className="text-base font-semibold text-navy">AI Content Generator</h2>
        <form onSubmit={handleGenerate} className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          <Select value={contentType} onChange={(e) => setContentType(e.target.value)}>
            <option value="whatsapp_message">WhatsApp Promo</option>
            <option value="instagram_caption">Instagram Caption</option>
            <option value="facebook_post">Facebook Post</option>
            <option value="product_description">Product Description</option>
            <option value="product_highlights">Product Highlights</option>
            <option value="festival_promotion">Festival Offer</option>
            <option value="business_introduction">Business Intro</option>
            <option value="tagline">Short Tagline</option>
            <option value="seo_description">SEO Description</option>
          </Select>
          <Select value={platform} onChange={(e) => setPlatform(e.target.value)}>
            <option value="whatsapp">WhatsApp</option>
            <option value="instagram">Instagram</option>
            <option value="facebook">Facebook</option>
            <option value="storefront">Storefront</option>
          </Select>
          <Select value={tone} onChange={(e) => setTone(e.target.value)}>
            <option value="friendly">Friendly</option>
            <option value="professional">Professional</option>
            <option value="traditional">Traditional</option>
            <option value="attractive">Attractive</option>
            <option value="promotional">Promotional</option>
          </Select>
          <Select value={language} onChange={(e) => setLanguage(e.target.value as "en" | "mr" | "hi")}>
            <option value="en">English</option>
            <option value="mr">मराठी</option>
            <option value="hi">हिंदी</option>
          </Select>
          <Select className="sm:col-span-2" value={productId} onChange={(e) => setProductId(e.target.value)}>
            <option value="">General business post (optional product)</option>
            {products.map((p) => (
              <option key={p.id} value={p.id}>{p.name} — ₹{p.price}</option>
            ))}
          </Select>
          <Input
            className="sm:col-span-2"
            placeholder="Specific offer or occasion notes (no unverified claims)"
            value={extra}
            onChange={(e) => setExtra(e.target.value)}
          />
          <div className="sm:col-span-2 lg:col-span-4">
            <Button type="submit" disabled={generating}>
              {generating ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
              Generate Draft
            </Button>
          </div>
        </form>
      </Card>

      <Card>
        <h2 className="text-base font-semibold text-navy">Saved Drafts</h2>
        {drafts.length === 0 ? (
          <p className="mt-3 text-sm text-text-secondary">No saved marketing drafts yet.</p>
        ) : (
          <div className="mt-4 space-y-3">
            {drafts.map((d) => (
              <div key={d.id} className="rounded-2xl border border-border-subtle bg-surface-muted p-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-navy">{d.title}</span>
                    <Badge variant="neutral">{d.platform}</Badge>
                    <Badge variant="primary">{d.language.toUpperCase()}</Badge>
                  </div>
                  <div className="flex gap-2">
                    <Button size="sm" variant="outline" onClick={() => void copyText(d.content_text)}>
                      <Copy className="h-3.5 w-3.5" /> Copy
                    </Button>
                    <Button size="sm" variant="ghost" onClick={() => void handleDelete(d.id)}>
                      <Trash2 className="h-3.5 w-3.5 text-error" />
                    </Button>
                  </div>
                </div>
                <Textarea readOnly className="mt-2 bg-white text-xs" value={d.content_text} />
              </div>
            ))}
          </div>
        )}
      </Card>

      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="flex items-center gap-2 text-base font-semibold text-navy">
            <Calendar className="h-4 w-4 text-primary" />
            Indian Festival Marketing Calendar
          </h2>
          <Badge variant="warning">Lunar dates configurable by admin</Badge>
        </div>
        {festivals.length === 0 ? (
          <p className="mt-3 text-sm text-text-secondary">
            Festival calendar entries appear after running <code>python -m app.scripts.seed_festivals</code>.
          </p>
        ) : (
          <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {festivals.map((f) => {
              const title = locale === "mr" ? f.name_mr : locale === "hi" ? f.name_hi : f.name_en;
              const idea = locale === "mr" ? f.campaign_idea_mr : locale === "hi" ? f.campaign_idea_hi : f.campaign_idea_en;
              return (
                <div key={f.id} className="rounded-2xl border border-border-subtle bg-surface-muted p-4">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-semibold text-navy">{title}</span>
                    <Badge variant="neutral">Month {f.typical_month}</Badge>
                  </div>
                  <p className="mt-1.5 text-xs text-text-secondary">{idea}</p>
                  <p className="mt-2 text-[11px] text-warning">
                    {f.is_date_verified && f.configured_date
                      ? `Verified date: ${f.configured_date}`
                      : f.is_lunar_calendar
                        ? "Lunar date — verify annually"
                        : "Fixed Gregorian occasion"}
                  </p>
                </div>
              );
            })}
          </div>
        )}
      </Card>
    </DashboardShell>
  );
}
