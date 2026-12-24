"use client";

import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  Bot,
  Check,
  CheckCircle2,
  ChevronDown,
  FileText,
  Globe,
  MessageCircle,
  Package,
  ShieldCheck,
  ShoppingBag,
  Sparkles,
  Store,
  Users,
  XCircle,
} from "lucide-react";
import { useState } from "react";

import { DashboardPreviewFrame } from "@/components/dashboard/dashboard-preview-frame";
import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { useLanguage } from "@/hooks/use-language";

const PROBLEMS = [
  "Relying only on scattered WhatsApp chats and Instagram DMs",
  "No professional website link customers can trust or search on Google",
  "Forgetting customer enquiries, follow-up dates, or phone numbers",
  "Manually sending product photos and prices again and again",
  "No clarity on stock levels, popular products, or monthly orders",
  "Struggling to write marketing posts in Marathi, Hindi, or English",
];

const SOLUTIONS = [
  "Your own shareable storefront URL like locallift.in/store/your-shop",
  "Structured product catalogue with photos, prices, and stock alerts",
  "Simple CRM keeping customer details, notes, and consent organized",
  "One-tap WhatsApp click-to-chat with pre-filled product enquiries",
  "Real database-backed dashboard, order workflow, and PDF invoices",
  "AI assistant drafting editable Marathi, Hindi, and English promotions",
];

const FEATURES = [
  {
    title: "Digital Storefront Builder",
    description:
      "Create a mobile-friendly, SEO-ready shop link with your logo, cover photo, business hours, gallery, and WhatsApp contact.",
    icon: Store,
  },
  {
    title: "Product Catalogue & Stock",
    description:
      "Add prices, discounts, categories, photos, and stock quantities with low-stock alerts and no negative stock errors.",
    icon: Package,
  },
  {
    title: "Simple Customer CRM",
    description:
      "Save customer enquiries, notes, cities, sources, follow-up reminders, and explicit marketing consent in one place.",
    icon: Users,
  },
  {
    title: "Orders & Basic Invoices",
    description:
      "Track enquiry-based and manual orders from New to Completed, then generate downloadable invoices with optional GST fields.",
    icon: FileText,
  },
  {
    title: "AI Business Assistant",
    description:
      "Draft Instagram captions, WhatsApp offers, festival campaigns, product descriptions, and EN/MR/HI translations before you approve.",
    icon: Bot,
  },
  {
    title: "WhatsApp Click-to-Chat",
    description:
      "Let customers enquire about specific products directly on WhatsApp using official wa.me links with zero unofficial automation.",
    icon: MessageCircle,
  },
];

const STEPS = [
  {
    step: "01",
    title: "Create your account & business profile",
    description:
      "Sign up, choose your business category, add your WhatsApp number, and claim your custom storefront link.",
  },
  {
    step: "02",
    title: "Add products, photos & pricing",
    description:
      "Upload items from your phone, set stock availability, and organize categories so customers browse easily.",
  },
  {
    step: "03",
    title: "Share your storefront & grow with AI",
    description:
      "Post your link on WhatsApp and Instagram, manage incoming enquiries, and create festival offers in seconds.",
  },
];

const CATEGORIES = [
  "Kirana & Retail Shops",
  "Clothing & Fashion Boutiques",
  "Home-Based Food Businesses",
  "Spices & Masala Manufacturers",
  "Small Manufacturing Units",
  "Wholesalers & Distributors",
  "Beauty Salons & Services",
  "Women-Led Businesses",
  "Freelancers & Professionals",
  "Local SMEs",
];

const PRICING_PLANS = [
  {
    name: "Free",
    price: "₹0",
    subtitle: "To get your shop online",
    products: "Up to 10 products",
    staff: "1 user",
    ai: "Limited AI drafts",
    analytics: "Basic analytics",
    highlighted: false,
  },
  {
    name: "Starter",
    price: "₹199",
    subtitle: "For growing solo shops",
    products: "Up to 50 products",
    staff: "1 user",
    ai: "Limited AI drafts",
    analytics: "Basic analytics",
    highlighted: false,
  },
  {
    name: "Growth",
    price: "₹499",
    subtitle: "For active local brands",
    products: "Up to 250 products",
    staff: "Up to 3 staff",
    ai: "More AI usage",
    analytics: "Advanced analytics",
    highlighted: true,
  },
  {
    name: "Pro",
    price: "₹999",
    subtitle: "For multi-staff SMEs",
    products: "Unlimited products",
    staff: "Up to 10 staff",
    ai: "Higher AI limits",
    analytics: "Advanced analytics",
    highlighted: false,
  },
];

const FAQS = [
  {
    q: "Do I need technical or coding skills to use LocalLift?",
    a: "No. LocalLift is designed for smartphone-first business owners. If you can use WhatsApp, you can set up your digital storefront and catalogue.",
  },
  {
    q: "Does LocalLift support Marathi and Hindi?",
    a: "Yes. Both the platform interface and the AI Business Assistant are built for English, Marathi (मराठी), and Hindi (हिंदी) with proper Devanagari font support.",
  },
  {
    q: "Will customers need to create an account to view my shop?",
    a: "No. Your public storefront link opens directly in any phone or desktop browser so customers can browse products and enquire immediately.",
  },
  {
    q: "How does the WhatsApp integration work?",
    a: "Phase 1 uses official WhatsApp click-to-chat (wa.me) links with pre-filled product messages. No unofficial bots or risky automation are used.",
  },
  {
    q: "Are paid subscription plans active right now?",
    a: "Not yet. The pricing tiers shown here are proposed pilot experiments. Paid billing will only be enabled once payment gateway verification and business approvals are configured.",
  },
  {
    q: "Is my business data kept private from other shops?",
    a: "Yes. Every business has strict tenant-level isolation in the database. Another business cannot read your private customers, enquiries, orders, or analytics.",
  },
];

export function HomePage() {
  const { t } = useLanguage();
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div className="min-h-screen bg-surface">
      <Navbar />

      <main>
        {/* Hero */}
        <section className="relative overflow-hidden border-b border-border-subtle bg-gradient-to-b from-surface-muted via-white to-white">
          <div className="mx-auto max-w-7xl px-4 pb-16 pt-12 sm:px-6 sm:pb-24 sm:pt-16 lg:px-8">
            <div className="mx-auto max-w-3xl text-center">
              <Badge variant="primary" className="mb-5">
                <Sparkles className="h-3.5 w-3.5" />
                {t.hero.badge}
              </Badge>
              <h1 className="text-3xl font-bold tracking-tight text-navy sm:text-5xl sm:leading-[1.15]">
                {t.hero.title}
              </h1>
              <p className="mx-auto mt-5 max-w-2xl text-base text-text-secondary sm:text-lg">
                {t.hero.subtitle}
              </p>
              <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
                <Link
                  href="/register"
                  className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-primary px-6 text-base font-semibold text-white shadow-sm transition-colors hover:bg-primary-hover sm:w-auto"
                >
                  {t.hero.primaryCta}
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <Link
                  href="#features"
                  className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl border border-border-subtle bg-white px-6 text-base font-semibold text-navy transition-colors hover:bg-surface-muted sm:w-auto"
                >
                  {t.hero.secondaryCta}
                </Link>
              </div>
              <p className="mt-4 text-xs font-medium text-text-secondary">
                {t.hero.note}
              </p>
            </div>

            <div className="mt-12">
              <DashboardPreviewFrame />
            </div>
          </div>
        </section>

        {/* Problems & Solutions */}
        <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <Badge>Why LocalLift</Badge>
            <h2 className="mt-3 text-2xl font-bold tracking-tight text-navy sm:text-3xl">
              Turn everyday business chaos into one calm workspace
            </h2>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-2">
            <Card className="border-error/15 bg-error-soft/20">
              <h3 className="flex items-center gap-2 text-lg font-semibold text-navy">
                <XCircle className="h-5 w-5 text-error" />
                Common Challenges Today
              </h3>
              <ul className="mt-4 space-y-3 text-sm text-text-secondary">
                {PROBLEMS.map((item) => (
                  <li key={item} className="flex items-start gap-2.5">
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-error" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </Card>

            <Card className="border-primary/20 bg-primary-soft/35">
              <h3 className="flex items-center gap-2 text-lg font-semibold text-navy">
                <CheckCircle2 className="h-5 w-5 text-success" />
                How LocalLift Helps
              </h3>
              <ul className="mt-4 space-y-3 text-sm text-navy">
                {SOLUTIONS.map((item) => (
                  <li key={item} className="flex items-start gap-2.5">
                    <Check className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </Card>
          </div>
        </section>

        {/* Core Features */}
        <section
          id="features"
          className="border-y border-border-subtle bg-surface-muted py-16 sm:py-20"
        >
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <Badge variant="primary">Core Features</Badge>
              <h2 className="mt-3 text-2xl font-bold tracking-tight text-navy sm:text-3xl">
                Everything a growing local business needs under one roof
              </h2>
              <p className="mt-3 text-sm text-text-secondary sm:text-base">
                Practical tools built for daily Indian business workflows —
                without bloated ERP complexity.
              </p>
            </div>

            <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
              {FEATURES.map((feature) => {
                const Icon = feature.icon;
                return (
                  <Card
                    key={feature.title}
                    className="flex h-full flex-col transition-shadow hover:shadow-md"
                  >
                    <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-primary-soft text-primary">
                      <Icon className="h-5 w-5" />
                    </div>
                    <h3 className="mt-4 text-lg font-semibold text-navy">
                      {feature.title}
                    </h3>
                    <p className="mt-2 text-sm text-text-secondary">
                      {feature.description}
                    </p>
                  </Card>
                );
              })}
            </div>

            <div className="mt-8 grid gap-4 sm:grid-cols-3">
              <div className="flex items-center gap-3 rounded-2xl border border-border-subtle bg-white px-5 py-4 text-sm text-navy">
                <Globe className="h-5 w-5 shrink-0 text-primary" />
                <span>Multilingual UI: English, मराठी &amp; हिंदी</span>
              </div>
              <div className="flex items-center gap-3 rounded-2xl border border-border-subtle bg-white px-5 py-4 text-sm text-navy">
                <BarChart3 className="h-5 w-5 shrink-0 text-primary" />
                <span>Honest analytics backed by real DB records</span>
              </div>
              <div className="flex items-center gap-3 rounded-2xl border border-border-subtle bg-white px-5 py-4 text-sm text-navy">
                <ShieldCheck className="h-5 w-5 shrink-0 text-primary" />
                <span>Tenant isolation &amp; DPDP-aligned privacy</span>
              </div>
            </div>
          </div>
        </section>

        {/* How It Works */}
        <section
          id="how-it-works"
          className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8"
        >
          <div className="mx-auto max-w-2xl text-center">
            <Badge>How It Works</Badge>
            <h2 className="mt-3 text-2xl font-bold tracking-tight text-navy sm:text-3xl">
              Go from local shop to digital brand in 3 simple steps
            </h2>
          </div>

          <div className="mt-12 grid gap-6 md:grid-cols-3">
            {STEPS.map((item) => (
              <Card key={item.step} className="relative">
                <span className="text-3xl font-bold text-primary/25">
                  {item.step}
                </span>
                <h3 className="mt-3 text-lg font-semibold text-navy">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm text-text-secondary">
                  {item.description}
                </p>
              </Card>
            ))}
          </div>
        </section>

        {/* Categories */}
        <section
          id="categories"
          className="border-y border-border-subtle bg-surface-muted py-16 sm:py-20"
        >
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <Badge>Supported Business Categories</Badge>
              <h2 className="mt-3 text-2xl font-bold tracking-tight text-navy sm:text-3xl">
                Designed for the real backbone of India&apos;s local economy
              </h2>
            </div>

            <div className="mt-10 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
              {CATEGORIES.map((category) => (
                <div
                  key={category}
                  className="flex items-center gap-2.5 rounded-2xl border border-border-subtle bg-white px-4 py-3.5 text-sm font-medium text-navy"
                >
                  <ShoppingBag className="h-4 w-4 shrink-0 text-primary" />
                  <span>{category}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Testimonials Placeholder (Honest) */}
        <section className="mx-auto max-w-7xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8">
          <div className="mx-auto max-w-2xl text-center">
            <Badge variant="warning">Pilot Partner Stories — Placeholder</Badge>
            <h2 className="mt-3 text-2xl font-bold tracking-tight text-navy sm:text-3xl">
              Real customer stories coming after our Maharashtra pilot
            </h2>
            <p className="mt-3 text-sm text-text-secondary">
              We do not publish fake reviews or invented customer counts. This
              section will display verified testimonials once pilot businesses
              begin using LocalLift.
            </p>
          </div>

          <div className="mt-10 grid gap-6 md:grid-cols-3">
            {[
              "Pilot Story Slot #1 — Home-Based Food / Masala Maker",
              "Pilot Story Slot #2 — Retail / Clothing Boutique",
              "Pilot Story Slot #3 — Local Manufacturer / Wholesaler",
            ].map((slot) => (
              <Card
                key={slot}
                className="border-dashed bg-surface-muted/70 text-text-secondary"
              >
                <p className="text-xs font-semibold uppercase tracking-wide text-primary">
                  Placeholder Card
                </p>
                <p className="mt-3 text-sm font-medium text-navy">{slot}</p>
                <p className="mt-2 text-xs text-text-secondary">
                  Reserved for a verified business owner quote and storefront
                  link after pilot onboarding.
                </p>
              </Card>
            ))}
          </div>
        </section>

        {/* Pricing */}
        <section
          id="pricing"
          className="border-y border-border-subtle bg-surface-muted py-16 sm:py-20"
        >
          <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
            <div className="mx-auto max-w-2xl text-center">
              <Badge variant="primary">Proposed Pricing Experiments</Badge>
              <h2 className="mt-3 text-2xl font-bold tracking-tight text-navy sm:text-3xl">
                Simple, affordable plans built for Indian small businesses
              </h2>
              <p className="mt-3 text-sm text-text-secondary">
                Paid checkout is not activated yet. Plans shown below represent
                our planned pilot pricing structure.
              </p>
            </div>

            <div className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {PRICING_PLANS.map((plan) => (
                <Card
                  key={plan.name}
                  className={
                    plan.highlighted
                      ? "flex flex-col border-2 border-primary ring-4 ring-primary/10"
                      : "flex flex-col"
                  }
                >
                  <div className="flex items-center justify-between">
                    <h3 className="text-lg font-semibold text-navy">
                      {plan.name}
                    </h3>
                    {plan.highlighted && (
                      <Badge variant="primary">Popular Plan</Badge>
                    )}
                  </div>
                  <p className="mt-1 text-xs text-text-secondary">
                    {plan.subtitle}
                  </p>
                  <p className="mt-5 text-3xl font-bold text-navy">
                    {plan.price}
                    <span className="text-sm font-normal text-text-secondary">
                      {" "}
                      / month
                    </span>
                  </p>

                  <ul className="mt-6 flex-1 space-y-2.5 text-sm text-text-secondary">
                    {[
                      "Digital storefront included",
                      plan.products,
                      "CRM & enquiries",
                      plan.ai,
                      plan.analytics,
                      plan.staff,
                    ].map((feature) => (
                      <li key={feature} className="flex items-center gap-2">
                        <Check className="h-4 w-4 shrink-0 text-primary" />
                        <span>{feature}</span>
                      </li>
                    ))}
                  </ul>

                  <Link
                    href="/register"
                    className={
                      plan.highlighted
                        ? "mt-6 inline-flex h-11 items-center justify-center rounded-xl bg-primary text-sm font-semibold text-white transition-colors hover:bg-primary-hover"
                        : "mt-6 inline-flex h-11 items-center justify-center rounded-xl border border-border-subtle bg-white text-sm font-semibold text-navy transition-colors hover:bg-surface-muted"
                    }
                  >
                    Join Pilot
                  </Link>
                </Card>
              ))}
            </div>
          </div>
        </section>

        {/* FAQ */}
        <section
          id="faq"
          className="mx-auto max-w-3xl px-4 py-16 sm:px-6 sm:py-20 lg:px-8"
        >
          <div className="text-center">
            <Badge>FAQ</Badge>
            <h2 className="mt-3 text-2xl font-bold tracking-tight text-navy sm:text-3xl">
              Frequently asked questions
            </h2>
          </div>

          <div className="mt-10 space-y-3">
            {FAQS.map((item, idx) => {
              const isOpen = openFaq === idx;
              return (
                <div
                  key={item.q}
                  className="overflow-hidden rounded-2xl border border-border-subtle bg-white"
                >
                  <button
                    type="button"
                    onClick={() => setOpenFaq(isOpen ? null : idx)}
                    className="flex w-full items-center justify-between gap-4 px-5 py-4 text-left text-sm font-semibold text-navy sm:text-base cursor-pointer"
                    aria-expanded={isOpen}
                  >
                    <span>{item.q}</span>
                    <ChevronDown
                      className={`h-4 w-4 shrink-0 text-text-secondary transition-transform ${
                        isOpen ? "rotate-180 text-primary" : ""
                      }`}
                    />
                  </button>
                  {isOpen && (
                    <div className="border-t border-border-subtle px-5 py-4 text-sm text-text-secondary">
                      {item.a}
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>

        {/* Final CTA */}
        <section className="mx-auto max-w-7xl px-4 pb-16 sm:px-6 sm:pb-20 lg:px-8">
          <div className="rounded-3xl bg-navy px-6 py-12 text-center text-white sm:px-12 sm:py-16">
            <h2 className="text-2xl font-bold tracking-tight sm:text-4xl">
              Ready to lift your local business online?
            </h2>
            <p className="mx-auto mt-4 max-w-xl text-sm text-slate-300 sm:text-base">
              Explore the dashboard layout today and follow our phased rollout
              as we launch authentication, storefronts, CRM, and Marathi/Hindi/English
              AI tools.
            </p>
            <div className="mt-8 flex flex-col items-center justify-center gap-3 sm:flex-row">
              <Link
                href="/register"
                className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-primary px-6 text-base font-semibold text-white transition-colors hover:bg-primary-hover sm:w-auto"
              >
                Start Free
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/dashboard"
                className="inline-flex h-12 w-full items-center justify-center gap-2 rounded-xl border border-white/25 bg-white/10 px-6 text-base font-semibold text-white transition-colors hover:bg-white/15 sm:w-auto"
              >
                View Dashboard Shell
              </Link>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
