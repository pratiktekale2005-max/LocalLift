"use client";

import Link from "next/link";
import {
  AlertCircle,
  CheckCircle2,
  Clock,
  Globe,
  Loader2,
  MapPin,
  MessageCircle,
  Phone,
  Share2,
  Star,
  Store,
} from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";

import { LanguageSwitcher } from "@/components/layout/language-switcher";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { useLanguage } from "@/hooks/use-language";
import {
  ApiError,
  enquiriesApi,
  resolveBackendAssetUrl,
  storefrontApi,
  type PublicStorefront,
} from "@/lib/api";

export function PublicStorefrontView({ store }: { store: PublicStorefront }) {
  const { t, locale } = useLanguage();
  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [shareNote, setShareNote] = useState<string | null>(null);

  // Enquiry form state
  const [eqName, setEqName] = useState("");
  const [eqPhone, setEqPhone] = useState("");
  const [eqEmail, setEqEmail] = useState("");
  const [eqProductId, setEqProductId] = useState("");
  const [eqMessage, setEqMessage] = useState("");
  const [eqConsentContact, setEqConsentContact] = useState(true);
  const [eqConsentMarketing, setEqConsentMarketing] = useState(false);
  const [eqWebsite, setEqWebsite] = useState(""); // honeypot
  const [submitting, setSubmitting] = useState(false);
  const [eqError, setEqError] = useState<string | null>(null);
  const [eqSuccess, setEqSuccess] = useState<string | null>(null);

  useEffect(() => {
    void storefrontApi.trackEvent(store.slug, "storefront_view");
  }, [store.slug]);

  const filteredProducts =
    selectedCategory === "all"
      ? store.products
      : store.products.filter((p) => p.category_id === selectedCategory);

  const categoryLabel =
    locale === "mr"
      ? store.category_name_mr
      : locale === "hi"
        ? store.category_name_hi
        : store.category_name_en;

  const logoSrc = resolveBackendAssetUrl(store.logo_url);

  const handleShare = async () => {
    const url = window.location.href;
    if (navigator.share) {
      try {
        await navigator.share({ title: store.name, text: store.headline ?? store.name, url });
        return;
      } catch {
        // Fallback to clipboard copy
      }
    }
    try {
      await navigator.clipboard.writeText(url);
      setShareNote(t.storefront.linkCopied);
      setTimeout(() => setShareNote(null), 2500);
    } catch {
      setShareNote(url);
    }
  };

  const handleEnquirySubmit = async (e: FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setEqError(null);
    setEqSuccess(null);
    try {
      await enquiriesApi.submitPublic(store.slug, {
        name: eqName,
        phone: eqPhone,
        email: eqEmail || undefined,
        product_id: eqProductId || null,
        message: eqMessage,
        consent_contact: eqConsentContact,
        consent_marketing: eqConsentMarketing,
        website: eqWebsite,
      });
      setEqName("");
      setEqPhone("");
      setEqEmail("");
      setEqProductId("");
      setEqMessage("");
      setEqConsentMarketing(false);
      setEqSuccess(t.storefront.enquirySuccess);
    } catch (err) {
      setEqError(err instanceof ApiError ? err.message : "Could not send enquiry.");
    } finally {
      setSubmitting(false);
    }
  };

  const accent = store.primary_color || "#2455D6";

  return (
    <div className="min-h-screen bg-surface-muted">
      {/* Top Bar */}
      <header className="sticky top-0 z-30 border-b border-border-subtle bg-white/95 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-6xl items-center justify-between px-4">
          <div className="flex items-center gap-2.5 min-w-0">
            {logoSrc ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={logoSrc}
                alt={store.name}
                className="h-8 w-8 rounded-lg border border-border-subtle object-cover"
              />
            ) : (
              <span
                className="flex h-8 w-8 items-center justify-center rounded-lg text-white shrink-0"
                style={{ backgroundColor: accent }}
              >
                <Store className="h-4 w-4" />
              </span>
            )}
            <span className="truncate text-sm font-bold text-navy">{store.name}</span>
          </div>
          <div className="flex items-center gap-2">
            <LanguageSwitcher />
            <Button variant="outline" size="sm" onClick={() => void handleShare()}>
              <Share2 className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">{t.storefront.shareStore}</span>
            </Button>
          </div>
        </div>
      </header>

      {shareNote && (
        <div className="mx-auto mt-3 max-w-6xl px-4">
          <div className="rounded-xl border border-success/25 bg-success-soft px-4 py-2 text-center text-xs font-medium text-success">
            {shareNote}
          </div>
        </div>
      )}

      <main className="mx-auto max-w-6xl space-y-8 px-4 py-6 sm:py-10">
        {/* Hero Card */}
        <section className="overflow-hidden rounded-3xl border border-border-subtle bg-white shadow-xs">
          <div className="h-2.5 w-full" style={{ backgroundColor: accent }} />
          <div className="p-6 sm:p-8">
            <div className="flex flex-col justify-between gap-6 md:flex-row md:items-center">
              <div className="flex items-start gap-4">
                {logoSrc ? (
                  // eslint-disable-next-line @next/next/no-img-element
                  <img
                    src={logoSrc}
                    alt={store.name}
                    className="h-16 w-16 rounded-2xl border border-border-subtle object-cover sm:h-20 sm:w-20"
                  />
                ) : (
                  <div
                    className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl text-white sm:h-20 sm:w-20"
                    style={{ backgroundColor: accent }}
                  >
                    <Store className="h-8 w-8" />
                  </div>
                )}
                <div>
                  {categoryLabel && <Badge variant="primary" className="mb-2">{categoryLabel}</Badge>}
                  <h1 className="text-2xl font-bold text-navy sm:text-3xl">{store.name}</h1>
                  {store.headline && (
                    <p className="mt-1 text-base font-medium text-text-primary">{store.headline}</p>
                  )}
                  {store.description && (
                    <p className="mt-2 max-w-2xl text-sm text-text-secondary">{store.description}</p>
                  )}
                </div>
              </div>

              <div className="flex flex-wrap gap-2.5 shrink-0">
                {store.whatsapp_url && (
                  <a
                    href={store.whatsapp_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={() => void storefrontApi.trackEvent(store.slug, "whatsapp_click")}
                    className="inline-flex h-11 items-center justify-center gap-2 rounded-xl bg-green-600 px-5 text-sm font-semibold text-white hover:bg-green-700"
                  >
                    <MessageCircle className="h-4 w-4" />
                    {t.storefront.whatsappEnquire}
                  </a>
                )}
                {store.phone && (
                  <a
                    href={`tel:${store.phone}`}
                    onClick={() => void storefrontApi.trackEvent(store.slug, "call_click")}
                    className="inline-flex h-11 items-center justify-center gap-2 rounded-xl border border-border-subtle bg-white px-5 text-sm font-semibold text-navy hover:bg-surface-muted"
                  >
                    <Phone className="h-4 w-4 text-primary" />
                    {t.storefront.callNow}
                  </a>
                )}
              </div>
            </div>

            <div className="mt-6 flex flex-wrap gap-5 border-t border-border-subtle pt-4 text-xs text-text-secondary">
              {store.show_address && (store.address || store.city) && (
                <span className="inline-flex items-center gap-1.5">
                  <MapPin className="h-3.5 w-3.5 text-primary" />
                  {[store.address, store.city, store.state, store.pincode].filter(Boolean).join(", ")}
                </span>
              )}
              {store.show_hours && store.operating_hours?.summary && (
                <span className="inline-flex items-center gap-1.5">
                  <Clock className="h-3.5 w-3.5 text-primary" />
                  {store.operating_hours.summary}
                </span>
              )}
              {store.social_links?.instagram && (
                <a
                  href={store.social_links.instagram}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-primary hover:underline"
                >
                  <Globe className="h-3.5 w-3.5" /> Instagram
                </a>
              )}
              {store.social_links?.facebook && (
                <a
                  href={store.social_links.facebook}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 text-primary hover:underline"
                >
                  <Globe className="h-3.5 w-3.5" /> Facebook
                </a>
              )}
            </div>
          </div>
        </section>

        {/* Featured Products */}
        {store.featured_products.length > 0 && (
          <section className="space-y-4">
            <h2 className="flex items-center gap-2 text-xl font-bold text-navy">
              <Star className="h-5 w-5 text-warning" />
              {t.storefront.featuredProducts}
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {store.featured_products.map((product) => {
                const imgSrc = resolveBackendAssetUrl(product.primary_image_url);
                return (
                  <Card key={product.id} className="flex flex-col p-4">
                    <div className="mb-3 flex h-44 items-center justify-center overflow-hidden rounded-xl bg-surface-muted">
                      {imgSrc ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img src={imgSrc} alt={product.name} className="h-full w-full object-cover" />
                      ) : (
                        <Store className="h-8 w-8 text-slate-300" />
                      )}
                    </div>
                    <h3 className="text-base font-semibold text-navy">{product.name}</h3>
                    {product.description && (
                      <p className="mt-1 line-clamp-2 text-xs text-text-secondary">
                        {product.description}
                      </p>
                    )}
                    {store.show_prices && product.price && (
                      <p className="mt-2 text-lg font-bold text-navy">
                        ₹{product.price}{" "}
                        {product.original_price && (
                          <span className="text-xs font-normal text-text-secondary line-through">
                            ₹{product.original_price}
                          </span>
                        )}
                      </p>
                    )}
                    <div className="mt-auto flex flex-wrap gap-2 pt-3">
                      {product.whatsapp_url && (
                        <a
                          href={product.whatsapp_url}
                          target="_blank"
                          rel="noopener noreferrer"
                          onClick={() =>
                            void storefrontApi.trackEvent(store.slug, "whatsapp_click", product.id)
                          }
                          className="inline-flex h-9 flex-1 items-center justify-center gap-1.5 rounded-xl bg-green-600 px-3 text-xs font-semibold text-white hover:bg-green-700"
                        >
                          <MessageCircle className="h-3.5 w-3.5" />
                          WhatsApp
                        </a>
                      )}
                      {store.enable_enquiries && (
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            setEqProductId(product.id);
                            setEqMessage(`I would like more details about ${product.name}.`);
                            document.getElementById("enquiry-form")?.scrollIntoView({ behavior: "smooth" });
                          }}
                        >
                          {t.storefront.sendEnquiry}
                        </Button>
                      )}
                    </div>
                  </Card>
                );
              })}
            </div>
          </section>
        )}

        {/* Full Product Catalogue */}
        <section className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-xl font-bold text-navy">{t.storefront.allProducts}</h2>
            {store.categories.length > 0 && (
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => setSelectedCategory("all")}
                  className={`rounded-full px-3.5 py-1.5 text-xs font-medium cursor-pointer ${
                    selectedCategory === "all"
                      ? "bg-primary text-white"
                      : "border border-border-subtle bg-white text-text-secondary"
                  }`}
                >
                  {t.storefront.allCategories}
                </button>
                {store.categories.map((cat) => (
                  <button
                    key={cat.id}
                    type="button"
                    onClick={() => setSelectedCategory(cat.id)}
                    className={`rounded-full px-3.5 py-1.5 text-xs font-medium cursor-pointer ${
                      selectedCategory === cat.id
                        ? "bg-primary text-white"
                        : "border border-border-subtle bg-white text-text-secondary"
                    }`}
                  >
                    {cat.name}
                  </button>
                ))}
              </div>
            )}
          </div>

          {filteredProducts.length === 0 ? (
            <Card className="py-10 text-center text-sm text-text-secondary">
              No products are listed in this category yet.
            </Card>
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {filteredProducts.map((product) => {
                const imgSrc = resolveBackendAssetUrl(product.primary_image_url);
                return (
                  <Card key={product.id} className="flex flex-col p-4">
                    <div className="mb-3 flex h-44 items-center justify-center overflow-hidden rounded-xl bg-surface-muted">
                      {imgSrc ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img src={imgSrc} alt={product.name} className="h-full w-full object-cover" />
                      ) : (
                        <Store className="h-8 w-8 text-slate-300" />
                      )}
                    </div>
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="text-base font-semibold text-navy">{product.name}</h3>
                      {product.status === "out_of_stock" && (
                        <Badge variant="warning">{t.storefront.outOfStock}</Badge>
                      )}
                    </div>
                    {product.category_name && (
                      <p className="text-[11px] text-text-secondary">{product.category_name}</p>
                    )}
                    {product.description && (
                      <p className="mt-1.5 line-clamp-2 text-xs text-text-secondary">
                        {product.description}
                      </p>
                    )}
                    {store.show_prices && product.price && (
                      <p className="mt-2 text-lg font-bold text-navy">
                        ₹{product.price}{" "}
                        {product.original_price && (
                          <span className="text-xs font-normal text-text-secondary line-through">
                            ₹{product.original_price}
                          </span>
                        )}
                      </p>
                    )}
                    {product.whatsapp_url && (
                      <a
                        href={product.whatsapp_url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="mt-auto inline-flex h-9 items-center justify-center gap-1.5 rounded-xl border border-green-600/30 bg-green-50 px-3 text-xs font-semibold text-green-700 hover:bg-green-100 mt-3"
                      >
                        <MessageCircle className="h-3.5 w-3.5" />
                        {t.storefront.whatsappEnquire}
                      </a>
                    )}
                  </Card>
                );
              })}
            </div>
          )}
        </section>

        {/* Public Enquiry Form */}
        {store.enable_enquiries && (
          <section id="enquiry-form">
            <Card>
              <h2 className="text-xl font-bold text-navy">{t.storefront.sendEnquiry}</h2>
              <p className="mt-1 text-sm text-text-secondary">
                Leave your details and {store.name} will contact you shortly.
              </p>

              {eqError && (
                <div role="alert" className="mt-4 flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error">
                  <AlertCircle className="h-4 w-4 shrink-0" />
                  <span>{eqError}</span>
                </div>
              )}
              {eqSuccess && (
                <div className="mt-4 flex items-center gap-2 rounded-xl border border-success/25 bg-success-soft p-3 text-sm text-success">
                  <CheckCircle2 className="h-4 w-4 shrink-0" />
                  <span>{eqSuccess}</span>
                </div>
              )}

              <form onSubmit={handleEnquirySubmit} className="mt-5 grid gap-4 sm:grid-cols-2">
                <Input required placeholder="Your name *" value={eqName} onChange={(e) => setEqName(e.target.value)} />
                <Input required placeholder="Phone / WhatsApp number *" value={eqPhone} onChange={(e) => setEqPhone(e.target.value)} />
                <Input type="email" placeholder="Email (optional)" value={eqEmail} onChange={(e) => setEqEmail(e.target.value)} />
                <Select value={eqProductId} onChange={(e) => setEqProductId(e.target.value)}>
                  <option value="">General enquiry (optional product)</option>
                  {store.products.map((p) => (
                    <option key={p.id} value={p.id}>{p.name}</option>
                  ))}
                </Select>
                <div className="sm:col-span-2">
                  <Textarea required placeholder="How can we help you? *" value={eqMessage} onChange={(e) => setEqMessage(e.target.value)} />
                </div>

                {/* Honeypot anti-spam field */}
                <input
                  type="text"
                  tabIndex={-1}
                  autoComplete="off"
                  className="hidden"
                  value={eqWebsite}
                  onChange={(e) => setEqWebsite(e.target.value)}
                  aria-hidden="true"
                />

                <div className="space-y-2 text-xs text-text-secondary sm:col-span-2">
                  <label className="flex items-start gap-2">
                    <input
                      type="checkbox"
                      checked={eqConsentContact}
                      onChange={(e) => setEqConsentContact(e.target.checked)}
                    />
                    <span>{t.storefront.consentContactLabel}</span>
                  </label>
                  <label className="flex items-start gap-2">
                    <input
                      type="checkbox"
                      checked={eqConsentMarketing}
                      onChange={(e) => setEqConsentMarketing(e.target.checked)}
                    />
                    <span>{t.storefront.consentMarketingLabel}</span>
                  </label>
                </div>

                <div className="sm:col-span-2">
                  <Button type="submit" size="lg" disabled={submitting}>
                    {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                    {t.storefront.sendEnquiry}
                  </Button>
                </div>
              </form>
            </Card>
          </section>
        )}
      </main>

      <footer className="mt-12 border-t border-border-subtle bg-white py-6 text-center text-xs text-text-secondary">
        <p>
          © {new Date().getFullYear()} {store.name} ·{" "}
          <Link href="/" className="font-medium text-primary hover:underline">
            {t.storefront.poweredBy}
          </Link>
        </p>
      </footer>
    </div>
  );
}
