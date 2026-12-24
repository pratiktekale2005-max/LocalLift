"use client";

import Link from "next/link";
import { ArrowRight, CreditCard, FileText } from "lucide-react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Card } from "@/components/ui/card";

export default function BillingOverviewPage() {
  return (
    <DashboardShell>
      <div>
        <h1 className="flex items-center gap-2 text-2xl font-bold text-navy">
          <CreditCard className="h-6 w-6 text-primary" />
          LocalLift Billing
        </h1>
        <p className="text-sm text-text-secondary">
          Manage payments made to LocalLift (separate from invoices you send to your own customers).
        </p>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card className="flex flex-col justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-navy">Subscription Plan &amp; Usage</h2>
            <p className="mt-1 text-sm text-text-secondary">View your active plan, limits, and upgrade options.</p>
          </div>
          <Link href="/dashboard/subscription" className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">
            Manage Subscription <ArrowRight className="h-4 w-4" />
          </Link>
        </Card>

        <Card className="flex flex-col justify-between gap-4">
          <div>
            <h2 className="text-lg font-semibold text-navy">Payment &amp; Receipt History</h2>
            <p className="mt-1 text-sm text-text-secondary">Review past LocalLift subscription receipts and transactions.</p>
          </div>
          <Link href="/dashboard/billing/history" className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">
            View History <ArrowRight className="h-4 w-4" />
          </Link>
        </Card>

        <Card className="flex flex-col justify-between gap-4 md:col-span-2">
          <div className="flex items-start gap-3">
            <FileText className="mt-0.5 h-5 w-5 text-primary" />
            <div>
              <h2 className="text-base font-semibold text-navy">Looking for customer business invoices?</h2>
              <p className="text-xs text-text-secondary">Invoices issued to your shop&apos;s customers are stored separately in the Invoices module.</p>
            </div>
          </div>
          <Link href="/dashboard/invoices" className="inline-flex items-center gap-1.5 text-sm font-semibold text-primary hover:underline">
            Open Business Invoices <ArrowRight className="h-4 w-4" />
          </Link>
        </Card>
      </div>
    </DashboardShell>
  );
}
