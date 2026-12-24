"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Bell,
  Bot,
  Boxes,
  CreditCard,
  ExternalLink,
  FileText,
  HelpCircle,
  LayoutDashboard,
  Lightbulb,
  Loader2,
  LogOut,
  Megaphone,
  Menu,
  MessageSquare,
  Package,
  Settings,
  Shield,
  ShoppingCart,
  Sparkles,
  Star,
  Users,
  X,
  Store,
} from "lucide-react";
import { useEffect, useState, type ReactNode } from "react";

import { BrandLogo } from "@/components/layout/brand-logo";
import { LanguageSwitcher } from "@/components/layout/language-switcher";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/hooks/use-auth";
import { useLanguage } from "@/hooks/use-language";
import { authApi } from "@/lib/api";
import { notificationsApi } from "@/lib/api-phase4";

export function DashboardShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, memberships, needsOnboarding, loading, apiReachable, logout } = useAuth();
  const { t, setLocale } = useLanguage();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  const activeBiz = memberships[0] ?? null;

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    } else if (!loading && user && needsOnboarding) {
      router.replace("/onboarding");
    }
  }, [loading, user, needsOnboarding, router]);

  useEffect(() => {
    if (!user || needsOnboarding) return;
    notificationsApi
      .list(undefined, true)
      .then((res) => setUnreadCount(res.meta.unread_count))
      .catch(() => undefined);
  }, [user, needsOnboarding, pathname]);

  const handleLanguageSync = async (nextLocale: "en" | "mr" | "hi") => {
    setLocale(nextLocale);
    try {
      await authApi.updateLanguage(nextLocale);
    } catch {
      // Non-fatal UI sync
    }
  };

  if (loading || !user) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center gap-3 bg-surface-muted px-4 text-center">
        <Loader2 className="h-6 w-6 animate-spin text-primary" />
        <p className="text-sm text-text-secondary">
          {apiReachable ? "Checking session..." : "Backend API / database not connected yet."}
        </p>
      </div>
    );
  }

  const navItems = [
    { label: t.dashboard.overview, href: "/dashboard", icon: LayoutDashboard },
    { label: t.dashboard.products, href: "/dashboard/products", icon: Package },
    { label: t.dashboard.inventory, href: "/dashboard/inventory", icon: Boxes },
    { label: t.dashboard.customers, href: "/dashboard/customers", icon: Users },
    { label: t.dashboard.enquiries, href: "/dashboard/enquiries", icon: MessageSquare },
    { label: t.dashboard.orders, href: "/dashboard/orders", icon: ShoppingCart },
    { label: t.dashboard.invoices, href: "/dashboard/invoices", icon: FileText },
    { label: t.dashboard.analytics, href: "/dashboard/analytics", icon: BarChart3 },
    { label: t.dashboard.insights, href: "/dashboard/insights", icon: Lightbulb },
    { label: t.dashboard.aiAssistant, href: "/dashboard/ai-assistant", icon: Bot },
    { label: t.dashboard.marketing, href: "/dashboard/marketing", icon: Megaphone },
    { label: t.dashboard.notifications, href: "/dashboard/notifications", icon: Bell },
    { label: t.dashboard.storefront, href: "/dashboard/storefront", icon: Store },
    { label: "Reviews", href: "/dashboard/reviews", icon: Star },
    { label: "Subscription", href: "/dashboard/subscription", icon: Sparkles },
    { label: "Billing", href: "/dashboard/billing", icon: CreditCard },
    { label: t.dashboard.support, href: "/dashboard/support", icon: HelpCircle },
    { label: t.dashboard.settings, href: "/dashboard/settings/business", icon: Settings },
  ];

  const isActive = (href: string) =>
    href === "/dashboard" ? pathname === "/dashboard" : pathname.startsWith(href);

  return (
    <div className="min-h-screen bg-surface-muted lg:flex">
      <aside className="hidden w-64 shrink-0 flex-col border-r border-border-subtle bg-white p-4 lg:flex">
        <div className="px-2 pb-4 pt-1">
          <BrandLogo />
        </div>
        {activeBiz && (
          <div className="mb-3 rounded-2xl border border-border-subtle bg-surface-muted p-3">
            <p className="truncate text-sm font-semibold text-navy">{activeBiz.business_name}</p>
            <Link
              href={`/store/${activeBiz.business_slug}`}
              target="_blank"
              className="mt-1 inline-flex items-center gap-1 text-xs font-medium text-primary hover:underline"
            >
              {t.dashboard.openStorefront}
              <ExternalLink className="h-3 w-3" />
            </Link>
          </div>
        )}
        <nav className="flex-1 space-y-0.5 overflow-y-auto" aria-label="Dashboard navigation">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <Link
                key={item.href}
                href={item.href}
                className={
                  isActive(item.href)
                    ? "flex items-center justify-between rounded-xl bg-primary-soft px-3 py-2 text-sm font-semibold text-primary"
                    : "flex items-center justify-between rounded-xl px-3 py-2 text-sm font-medium text-text-secondary hover:bg-surface-muted hover:text-navy"
                }
              >
                <span className="flex items-center gap-2.5">
                  <Icon className="h-4 w-4" />
                  <span>{item.label}</span>
                </span>
                {item.href === "/dashboard/notifications" && unreadCount > 0 && (
                  <span className="rounded-full bg-primary px-2 py-0.5 text-[10px] font-bold text-white">
                    {unreadCount}
                  </span>
                )}
              </Link>
            );
          })}
          {user.platform_role === "super_admin" && (
            <Link
              href="/admin"
              className="mt-2 flex items-center gap-2.5 rounded-xl border border-navy/15 bg-navy/5 px-3 py-2 text-sm font-semibold text-navy"
            >
              <Shield className="h-4 w-4 text-primary" />
              <span>Super Admin</span>
            </Link>
          )}
        </nav>

        <div className="mt-4 rounded-2xl border border-border-subtle bg-surface-muted p-3 text-xs">
          <p className="font-semibold text-navy">{user.full_name}</p>
          <p className="truncate text-text-secondary">{user.email}</p>
          <button
            type="button"
            onClick={async () => {
              await logout();
              router.push("/login");
            }}
            className="mt-2.5 inline-flex items-center gap-1.5 font-semibold text-error hover:underline cursor-pointer"
          >
            <LogOut className="h-3.5 w-3.5" />
            {t.dashboard.signOut}
          </button>
        </div>
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-navy/40" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10 flex w-72 flex-col bg-white p-4 shadow-xl">
            <div className="mb-3 flex items-center justify-between">
              <BrandLogo />
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                className="rounded-lg p-1.5 text-navy hover:bg-surface-muted"
                aria-label="Close navigation"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <nav className="flex-1 space-y-1 overflow-y-auto">
              {navItems.map((item) => {
                const Icon = item.icon;
                return (
                  <Link
                    key={item.href}
                    href={item.href}
                    onClick={() => setMobileOpen(false)}
                    className={
                      isActive(item.href)
                        ? "flex items-center gap-3 rounded-xl bg-primary-soft px-3 py-2 text-sm font-semibold text-primary"
                        : "flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium text-text-secondary hover:bg-surface-muted"
                    }
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </Link>
                );
              })}
            </nav>
            <button
              type="button"
              onClick={async () => {
                setMobileOpen(false);
                await logout();
                router.push("/login");
              }}
              className="mt-3 inline-flex h-10 items-center justify-center gap-2 rounded-xl border border-error/25 text-sm font-medium text-error"
            >
              <LogOut className="h-4 w-4" />
              {t.dashboard.signOut}
            </button>
          </div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-border-subtle bg-white px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="inline-flex h-10 w-10 items-center justify-center rounded-xl border border-border-subtle text-navy lg:hidden cursor-pointer"
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <Badge variant="success" className="hidden sm:inline-flex">
              {activeBiz ? `${activeBiz.business_name} · ${activeBiz.role}` : t.dashboard.previewBadge}
            </Badge>
          </div>

          <div className="flex items-center gap-2 sm:gap-3">
            <LanguageSwitcher onSelectLocale={(next) => void handleLanguageSync(next)} />
            <Link
              href="/dashboard/notifications"
              className="relative inline-flex h-10 w-10 items-center justify-center rounded-xl border border-border-subtle bg-white text-navy hover:bg-surface-muted"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-primary px-1 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </Link>
          </div>
        </header>

        <main className="mx-auto w-full max-w-6xl space-y-6 p-4 sm:p-6 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
