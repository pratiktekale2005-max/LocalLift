"use client";

import Link from "next/link";

import { BrandLogo } from "@/components/layout/brand-logo";
import { useLanguage } from "@/hooks/use-language";

export function Footer() {
  const { t } = useLanguage();

  return (
    <footer className="bg-navy text-slate-300">
      <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
        <div className="grid gap-10 md:grid-cols-4">
          <div className="md:col-span-2">
            <BrandLogo inverted />
            <p className="mt-3 max-w-md text-sm text-slate-300">
              {t.brandTagline} Built to help small shops, home-based makers,
              manufacturers, and independent service providers across India grow
              online simply.
            </p>
            <p className="mt-4 text-xs text-slate-400">
              Initial pilot focus: Maharashtra · Supported languages: English,
              मराठी, हिंदी
            </p>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-white">Platform</h3>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link href="#features" className="hover:text-white">
                  Features
                </Link>
              </li>
              <li>
                <Link href="#how-it-works" className="hover:text-white">
                  How It Works
                </Link>
              </li>
              <li>
                <Link href="#pricing" className="hover:text-white">
                  Pricing
                </Link>
              </li>
              <li>
                <Link href="/dashboard" className="hover:text-white">
                  Dashboard Preview
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-sm font-semibold text-white">Access</h3>
            <ul className="mt-3 space-y-2 text-sm">
              <li>
                <Link href="/register" className="hover:text-white">
                  Start Free
                </Link>
              </li>
              <li>
                <Link href="/login" className="hover:text-white">
                  Login
                </Link>
              </li>
              <li>
                <Link href="#faq" className="hover:text-white">
                  FAQ
                </Link>
              </li>
              <li>
                <span className="text-slate-400">
                  Privacy Policy &amp; Terms (Phase 2)
                </span>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-3 border-t border-white/10 pt-6 text-xs text-slate-400 sm:flex-row sm:items-center">
          <p>© {new Date().getFullYear()} LocalLift. All rights reserved.</p>
          <p>
            No fabricated stats or reviews. Proposed pricing plans shown for
            pilot validation.
          </p>
        </div>
      </div>
    </footer>
  );
}
