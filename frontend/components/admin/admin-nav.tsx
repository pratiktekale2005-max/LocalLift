"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { ArrowLeft } from "lucide-react";

import { BrandLogo } from "@/components/layout/brand-logo";

const ADMIN_LINKS = [
  { href: "/admin", label: "Overview" },
  { href: "/admin/businesses", label: "Businesses" },
  { href: "/admin/reviews", label: "Reviews" },
  { href: "/admin/support", label: "Support" },
  { href: "/admin/billing", label: "Billing" },
  { href: "/admin/audit-logs", label: "Audit Logs" },
];

export function AdminNav() {
  const pathname = usePathname();
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <BrandLogo />
        <Link
          href="/dashboard"
          className="inline-flex h-10 items-center gap-1.5 rounded-xl border border-border-subtle bg-white px-4 text-sm font-medium text-navy hover:bg-surface-muted"
        >
          <ArrowLeft className="h-4 w-4" /> Dashboard
        </Link>
      </div>
      <nav className="flex flex-wrap gap-2" aria-label="Super Admin navigation">
        {ADMIN_LINKS.map((item) => {
          const active = pathname === item.href;
          return (
            <Link
              key={item.href}
              href={item.href}
              className={
                active
                  ? "rounded-xl bg-primary px-3.5 py-2 text-xs font-semibold text-white"
                  : "rounded-xl border border-border-subtle bg-white px-3.5 py-2 text-xs font-medium text-navy hover:bg-surface-muted"
              }
            >
              {item.label}
            </Link>
          );
        })}
      </nav>
    </div>
  );
}
