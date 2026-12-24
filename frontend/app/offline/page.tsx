import Link from "next/link";
import { WifiOff } from "lucide-react";

import { Card } from "@/components/ui/card";

export default function OfflinePage() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-surface-muted px-4">
      <Card className="max-w-md text-center">
        <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-warning-soft text-warning">
          <WifiOff className="h-6 w-6" />
        </span>
        <h1 className="mt-4 text-2xl font-bold text-navy">You are currently offline</h1>
        <p className="mt-2 text-sm text-text-secondary">
          For your security, LocalLift does not cache private customer records,
          orders, invoices, or payment details offline. Please reconnect to the
          internet to access your dashboard.
        </p>
        <Link
          href="/"
          className="mt-6 inline-flex h-11 items-center justify-center rounded-xl bg-primary px-5 text-sm font-semibold text-white"
        >
          Try Again
        </Link>
      </Card>
    </div>
  );
}
