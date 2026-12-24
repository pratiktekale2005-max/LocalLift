"use client";

import Link from "next/link";
import { Check } from "lucide-react";
import { useEffect, useState } from "react";

import { Footer } from "@/components/layout/footer";
import { Navbar } from "@/components/layout/navbar";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { billingApi, type SubscriptionPlanItem } from "@/lib/api-phase5";

const FALLBACK_PLANS: SubscriptionPlanItem[] = [
  { id: "free", code: "free", name: "Free", description: "Basic storefront & enquiries", price_monthly_inr: "0.00", entitlements: { max_products: 10, monthly_ai_requests: 10, max_staff: 1 } },
  { id: "starter", code: "starter", name: "Starter", description: "More products, CRM & inventory", price_monthly_inr: "199.00", entitlements: { max_products: 50, monthly_ai_requests: 30, max_staff: 1 } },
  { id: "growth", code: "growth", name: "Growth", description: "AI allowance, analytics & insights", price_monthly_inr: "499.00", entitlements: { max_products: 250, monthly_ai_requests: 150, max_staff: 3 } },
  { id: "pro", code: "pro", name: "Pro", description: "Higher limits & priority support", price_monthly_inr: "999.00", entitlements: { max_products: -1, monthly_ai_requests: 500, max_staff: 10 } },
];

export default function PricingPage() {
  const [plans, setPlans] = useState<SubscriptionPlanItem[]>(FALLBACK_PLANS);
  const [isFallback, setIsFallback] = useState(true);

  useEffect(() => {
    billingApi
      .listPlans()
      .then((res) => {
        if (res.data.length > 0) {
          setPlans(res.data);
          setIsFallback(false);
        }
      })
      .catch(() => undefined);
  }, []);

  return (
    <div className="min-h-screen bg-surface-muted">
      <Navbar />
      <main className="mx-auto max-w-6xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="mx-auto max-w-2xl text-center">
          <Badge variant="warning">Experimental Pricing Plans — Pilot Validation</Badge>
          <h1 className="mt-3 text-3xl font-bold text-navy sm:text-4xl">
            Simple plans built for Indian small businesses
          </h1>
          <p className="mt-2 text-sm text-text-secondary">
            {isFallback
              ? "Showing proposed pilot plan structure. Live billing activates only once payment gateway credentials are configured."
              : "Live plans loaded directly from platform configuration."}
          </p>
        </div>

        <div className="mt-10 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {plans.map((plan) => {
            const mp = plan.entitlements.max_products;
            const ai = plan.entitlements.monthly_ai_requests;
            const staff = plan.entitlements.max_staff;
            const highlight = plan.code === "growth";
            return (
              <Card key={plan.code} className={`flex flex-col ${highlight ? "border-2 border-primary" : ""}`}>
                <h2 className="text-lg font-semibold text-navy">{plan.name}</h2>
                <p className="mt-1 text-xs text-text-secondary">{plan.description}</p>
                <p className="mt-4 text-3xl font-bold text-navy">
                  ₹{Number(plan.price_monthly_inr).toFixed(0)}
                  <span className="text-xs font-normal text-text-secondary"> / month</span>
                </p>
                <ul className="mt-5 flex-1 space-y-2 text-xs text-text-secondary">
                  <li className="flex items-center gap-2"><Check className="h-3.5 w-3.5 text-primary" /> {mp === -1 ? "Unlimited products" : `${mp ?? "—"} products`}</li>
                  <li className="flex items-center gap-2"><Check className="h-3.5 w-3.5 text-primary" /> {ai ?? "—"} AI requests / month</li>
                  <li className="flex items-center gap-2"><Check className="h-3.5 w-3.5 text-primary" /> Up to {staff ?? 1} user(s)</li>
                  <li className="flex items-center gap-2"><Check className="h-3.5 w-3.5 text-primary" /> Public storefront included</li>
                </ul>
                <Link
                  href="/register"
                  className={`mt-6 inline-flex h-10 items-center justify-center rounded-xl text-sm font-semibold ${
                    highlight ? "bg-primary text-white hover:bg-primary-hover" : "border border-border-subtle bg-white text-navy hover:bg-surface-muted"
                  }`}
                >
                  Get Started
                </Link>
              </Card>
            );
          })}
        </div>
      </main>
      <Footer />
    </div>
  );
}
