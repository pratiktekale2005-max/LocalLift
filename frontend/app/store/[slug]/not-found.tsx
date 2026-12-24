import Link from "next/link";
import { Store } from "lucide-react";

import { Card } from "@/components/ui/card";

export default function StorefrontNotFound() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-surface-muted px-4">
      <Card className="max-w-md text-center">
        <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-primary-soft text-primary">
          <Store className="h-6 w-6" />
        </span>
        <h1 className="mt-4 text-2xl font-bold text-navy">Storefront not found</h1>
        <p className="mt-2 text-sm text-text-secondary">
          This digital storefront link may be incorrect, hidden by the owner, or
          not published yet.
        </p>
        <Link
          href="/"
          className="mt-6 inline-flex h-11 items-center justify-center rounded-xl bg-primary px-5 text-sm font-semibold text-white hover:bg-primary-hover"
        >
          Back to LocalLift
        </Link>
      </Card>
    </div>
  );
}
