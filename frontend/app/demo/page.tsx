"use client";

import Link from "next/link";
import {
  ArrowRight,
  BarChart3,
  Bot,
  Boxes,
  FileText,
  MapPin,
  MessageCircle,
  Package,
  Store,
} from "lucide-react";
import { useState } from "react";

import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";

const DEMO_PRODUCTS = [
  { name: "Karmala Kanda Lasun Masala (250g)", category: "Spices", price: "₹145", stock: "38 packs" },
  { name: "Homemade Goda Masala (200g)", category: "Spices", price: "₹130", stock: "6 packs (Low)" },
  { name: "Haldi Powder — Pure Turmeric (500g)", category: "Powders", price: "₹190", stock: "22 packs" },
  { name: "Diwali Faral Gift Box (1kg)", category: "Seasonal", price: "₹650", stock: "14 boxes" },
];

type DemoTab = "storefront" | "dashboard" | "inventory" | "analytics" | "ai" | "invoice";

export default function DemoBusinessPage() {
  const [tab, setTab] = useState<DemoTab>("storefront");

  const tabs: Array<{ id: DemoTab; label: string; icon: typeof Store }> = [
    { id: "storefront", label: "Storefront", icon: Store },
    { id: "dashboard", label: "Dashboard", icon: Package },
    { id: "inventory", label: "Inventory", icon: Boxes },
    { id: "analytics", label: "Analytics", icon: BarChart3 },
    { id: "ai", label: "AI Marketing", icon: Bot },
    { id: "invoice", label: "Invoice", icon: FileText },
  ];

  return (
    <div className="min-h-screen bg-surface-muted">
      <Navbar />
      <main className="mx-auto max-w-6xl space-y-6 px-4 py-10 sm:px-6 lg:px-8">
        <div className="rounded-2xl border border-warning/40 bg-warning-soft px-4 py-3 text-xs font-medium text-warning">
          <strong>Fictional Demonstration Data:</strong> Sahyadri Foods &amp; Masale (Karmala, Maharashtra) is a sample read-only demo created purely to showcase LocalLift. No real customer orders, payments, reviews, or statistics are shown here.
        </div>

        <Card className="border-amber-600/25 bg-white">
          <div className="flex flex-col justify-between gap-4 md:flex-row md:items-center">
            <div>
              <Badge variant="warning">Interactive Read-Only Demo · Food &amp; Spices Theme</Badge>
              <h1 className="mt-2 text-2xl font-bold text-navy sm:text-3xl">
                Sahyadri Foods &amp; Masale
              </h1>
              <p className="mt-1 flex items-center gap-1.5 text-sm text-text-secondary">
                <MapPin className="h-4 w-4 text-amber-700" />
                Karmala, Solapur District, Maharashtra, India
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <Link
                href="/register"
                className="inline-flex h-11 items-center gap-2 rounded-xl bg-primary px-5 text-sm font-semibold text-white hover:bg-primary-hover"
              >
                Create Your Free Store <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </Card>

        <div className="flex flex-wrap gap-2">
          {tabs.map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setTab(t.id)}
                className={`inline-flex h-10 items-center gap-2 rounded-xl px-4 text-sm font-medium cursor-pointer ${
                  tab === t.id
                    ? "bg-primary text-white shadow-xs"
                    : "border border-border-subtle bg-white text-text-secondary hover:text-navy"
                }`}
              >
                <Icon className="h-4 w-4" />
                {t.label}
              </button>
            );
          })}
        </div>

        {tab === "storefront" && (
          <div className="space-y-4">
            <Card className="bg-gradient-to-r from-amber-700 to-amber-600 text-white">
              <p className="text-xs uppercase tracking-wide text-amber-100">Sample Storefront Banner</p>
              <h2 className="mt-1 text-2xl font-bold">Traditional Karmala Spices &amp; Homemade Masale</h2>
              <p className="mt-2 max-w-2xl text-sm text-amber-50">
                Sample storefront preview demonstrating category filters, clear pricing, and WhatsApp enquiry buttons.
              </p>
            </Card>
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {DEMO_PRODUCTS.map((p) => (
                <Card key={p.name} className="flex flex-col p-4">
                  <div className="mb-3 flex h-28 items-center justify-center rounded-xl bg-amber-50 text-xs font-medium text-amber-800">
                    Demo Product Photo
                  </div>
                  <Badge variant="neutral" className="w-fit">{p.category}</Badge>
                  <h3 className="mt-2 text-sm font-semibold text-navy">{p.name}</h3>
                  <p className="mt-1 text-lg font-bold text-navy">{p.price} <span className="text-[11px] font-normal text-text-secondary">(Demo)</span></p>
                  <span className="mt-3 inline-flex h-9 items-center justify-center gap-1.5 rounded-xl bg-green-600/90 text-xs font-semibold text-white">
                    <MessageCircle className="h-3.5 w-3.5" /> WhatsApp Enquiry (Preview)
                  </span>
                </Card>
              ))}
            </div>
          </div>
        )}

        {tab === "dashboard" && (
          <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
            {[
              ["Sample Products", "4"],
              ["Sample Enquiries", "12 (Demo)"],
              ["Sample Orders", "8 (Demo)"],
              ["Sample Customers", "15 (Demo)"],
            ].map(([label, val]) => (
              <Card key={label}><p className="text-xs text-text-secondary">{label}</p><p className="mt-1 text-2xl font-bold text-navy">{val}</p></Card>
            ))}
          </div>
        )}

        {tab === "inventory" && (
          <Card>
            <h2 className="text-base font-semibold text-navy">Sample Inventory Status (Demo Only)</h2>
            <ul className="mt-3 divide-y divide-border-subtle text-sm">
              {DEMO_PRODUCTS.map((p) => (
                <li key={p.name} className="flex items-center justify-between py-2.5">
                  <span className="text-navy">{p.name}</span>
                  <Badge variant={p.stock.includes("Low") ? "warning" : "success"}>{p.stock}</Badge>
                </li>
              ))}
            </ul>
          </Card>
        )}

        {tab === "analytics" && (
          <Card>
            <h2 className="text-base font-semibold text-navy">Sample Monthly Trend (Fictional Demo Data)</h2>
            <div className="mt-4 flex h-36 items-end gap-3">
              {[35, 50, 42, 68, 55, 78, 90].map((h, i) => (
                <div key={i} className="flex-1 rounded-t-lg bg-primary/80" style={{ height: `${h}%` }} />
              ))}
            </div>
          </Card>
        )}

        {tab === "ai" && (
          <Card className="border-primary/25 bg-primary-soft/40">
            <Badge variant="primary">Sample Marathi WhatsApp Draft (Demo)</Badge>
            <p className="mt-3 whitespace-pre-wrap text-sm leading-relaxed text-navy">
              नमस्कार! करमाळा येथील सह्याद्री फूड्स अँड मसाले मध्ये आपले स्वागत आहे. (नमुना संदेश)
              घरगुती कांदा लसूण मसाला आणि गोडा मसाल्याची माहिती पाहण्यासाठी आमच्या डिजिटल दुकानाला भेट द्या!
            </p>
          </Card>
        )}

        {tab === "invoice" && (
          <Card>
            <div className="flex justify-between">
              <div>
                <h2 className="text-lg font-bold text-navy">Sahyadri Foods &amp; Masale (DEMO)</h2>
                <p className="text-xs text-text-secondary">Karmala, Maharashtra · Sample Invoice Layout</p>
              </div>
              <Badge variant="warning">DEMO INVOICE — NOT A REAL BILL</Badge>
            </div>
            <div className="mt-4 rounded-xl bg-surface-muted p-4 text-sm text-navy">
              <p>Karmala Kanda Lasun Masala × 2 — Rs. 290.00</p>
              <p className="mt-2 font-bold">Sample Total: Rs. 290.00</p>
            </div>
          </Card>
        )}

        <div className="rounded-3xl bg-navy p-8 text-center text-white">
          <h2 className="text-2xl font-bold">Start Your Business Online with LocalLift</h2>
          <p className="mx-auto mt-2 max-w-xl text-sm text-slate-300">
            Create your own real storefront in minutes using Marathi, Hindi, or English.
          </p>
          <Link
            href="/register"
            className="mt-5 inline-flex h-12 items-center gap-2 rounded-xl bg-primary px-6 text-sm font-semibold text-white hover:bg-primary-hover"
          >
            Create Your LocalLift Account <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </main>
      <Footer />
    </div>
  );
}
