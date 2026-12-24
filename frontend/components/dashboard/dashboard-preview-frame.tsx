"use client";

import {
  BarChart3,
  MessageSquare,
  Package,
  Sparkles,
  Store,
  Users,
} from "lucide-react";

import { useLanguage } from "@/hooks/use-language";

export function DashboardPreviewFrame() {
  const { t } = useLanguage();

  const metrics = [
    { label: t.dashboard.kpiEnquiries, value: "—", icon: MessageSquare },
    { label: t.dashboard.kpiProducts, value: "—", icon: Package },
    { label: t.dashboard.kpiCustomers, value: "—", icon: Users },
    { label: t.dashboard.analytics, value: "—", icon: BarChart3 },
  ];

  return (
    <div className="rounded-3xl border border-border-subtle bg-white p-3 shadow-lg shadow-navy/5 sm:p-4">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-2xl bg-surface-muted px-4 py-2.5">
        <div className="flex items-center gap-2">
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          <span className="h-2.5 w-2.5 rounded-full bg-slate-300" />
          <span className="ml-2 text-xs font-medium text-text-secondary">
            locallift.in/store/your-business-name
          </span>
        </div>
        <span className="rounded-full border border-warning/30 bg-warning-soft px-2.5 py-0.5 text-[11px] font-medium text-warning">
          {t.hero.previewLabel}
        </span>
      </div>

      <div className="grid gap-3 md:grid-cols-12">
        <aside className="hidden rounded-2xl bg-navy p-4 text-white md:col-span-3 md:flex md:flex-col md:gap-2">
          <div className="mb-2 flex items-center gap-2 text-sm font-semibold">
            <Store className="h-4 w-4 text-blue-300" />
            <span>LocalLift Studio</span>
          </div>
          {[
            t.dashboard.overview,
            t.dashboard.storefront,
            t.dashboard.products,
            t.dashboard.customers,
            t.dashboard.orders,
            t.dashboard.aiAssistant,
          ].map((item, idx) => (
            <div
              key={item}
              className={
                idx === 0
                  ? "rounded-xl bg-primary px-3 py-2 text-xs font-medium text-white"
                  : "rounded-xl px-3 py-2 text-xs text-slate-300"
              }
            >
              {item}
            </div>
          ))}
        </aside>

        <div className="space-y-3 md:col-span-9">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            {metrics.map((metric) => {
              const Icon = metric.icon;
              return (
                <div
                  key={metric.label}
                  className="rounded-2xl border border-border-subtle bg-surface-muted p-3.5"
                >
                  <div className="flex items-center justify-between text-text-secondary">
                    <span className="text-[11px] font-medium">{metric.label}</span>
                    <Icon className="h-3.5 w-3.5 text-primary" />
                  </div>
                  <p className="mt-2 text-lg font-bold text-navy">{metric.value}</p>
                  <p className="text-[10px] text-text-secondary">
                    Connects to live DB
                  </p>
                </div>
              );
            })}
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-2xl border border-border-subtle bg-white p-4 sm:col-span-2">
              <p className="text-xs font-semibold text-navy">
                Storefront &amp; Enquiry Trend
              </p>
              <p className="mt-0.5 text-[11px] text-text-secondary">
                Empty-state chart layout — populated strictly from real records
              </p>
              <div className="mt-4 flex h-24 items-end gap-2">
                {[28, 42, 34, 58, 48, 66, 54].map((h, i) => (
                  <div
                    key={i}
                    className="flex-1 rounded-t-lg bg-primary-soft"
                    style={{ height: `${h}%` }}
                  />
                ))}
              </div>
            </div>

            <div className="rounded-2xl border border-primary/20 bg-primary-soft/60 p-4">
              <div className="flex items-center gap-1.5 text-xs font-semibold text-primary">
                <Sparkles className="h-3.5 w-3.5" />
                <span>AI Assistant</span>
              </div>
              <p className="mt-2 text-[11px] leading-relaxed text-navy">
                Draft WhatsApp messages, Instagram captions, and festival offers
                in English, मराठी, or हिंदी — always editable before you share.
              </p>
              <div className="mt-3 rounded-xl bg-white px-2.5 py-2 text-[11px] text-text-secondary border border-border-subtle">
                “Diwali promo message for homemade masala in Marathi”
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
