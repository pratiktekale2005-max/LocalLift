"use client";

import Link from "next/link";
import { Menu, X } from "lucide-react";
import { useState } from "react";

import { BrandLogo } from "@/components/layout/brand-logo";
import { LanguageSwitcher } from "@/components/layout/language-switcher";
import { useLanguage } from "@/hooks/use-language";

export function Navbar() {
  const { t } = useLanguage();
  const [open, setOpen] = useState(false);

  const navItems = [
    { href: "#features", label: t.nav.features },
    { href: "/demo", label: "Demo" },
    { href: "#categories", label: t.nav.categories },
    { href: "/pricing", label: t.nav.pricing },
    { href: "#faq", label: t.nav.faq },
    { href: "/dashboard", label: t.nav.dashboardPreview },
  ];

  return (
    <header className="sticky top-0 z-40 border-b border-border-subtle bg-white/95 backdrop-blur">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
        <BrandLogo />

        <nav className="hidden items-center gap-6 lg:flex" aria-label="Primary">
          {navItems.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-text-secondary transition-colors hover:text-primary"
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <LanguageSwitcher />
          <Link
            href="/login"
            className="rounded-xl px-3.5 py-2 text-sm font-medium text-text-primary transition-colors hover:bg-surface-muted"
          >
            {t.nav.login}
          </Link>
          <Link
            href="/register"
            className="rounded-xl bg-primary px-4 py-2 text-sm font-semibold text-white shadow-xs transition-colors hover:bg-primary-hover"
          >
            {t.nav.startFree}
          </Link>
        </div>

        <button
          type="button"
          onClick={() => setOpen((prev) => !prev)}
          className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-border-subtle text-navy lg:hidden cursor-pointer"
          aria-label="Toggle navigation menu"
          aria-expanded={open}
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-border-subtle bg-white px-4 py-4 lg:hidden">
          <div className="flex flex-col gap-2">
            {navItems.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setOpen(false)}
                className="rounded-xl px-3 py-2.5 text-sm font-medium text-text-primary hover:bg-surface-muted"
              >
                {item.label}
              </Link>
            ))}
            <div className="pt-2">
              <LanguageSwitcher className="w-full justify-between" />
            </div>
            <div className="mt-2 grid grid-cols-2 gap-2">
              <Link
                href="/login"
                onClick={() => setOpen(false)}
                className="flex h-11 items-center justify-center rounded-xl border border-border-subtle text-sm font-medium text-navy"
              >
                {t.nav.login}
              </Link>
              <Link
                href="/register"
                onClick={() => setOpen(false)}
                className="flex h-11 items-center justify-center rounded-xl bg-primary text-sm font-semibold text-white"
              >
                {t.nav.startFree}
              </Link>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
