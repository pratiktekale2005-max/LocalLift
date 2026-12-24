import { ApiError } from "@/lib/api";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

function getCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

async function call<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers);
  if (!headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const method = (options.method ?? "GET").toUpperCase();
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrf = getCookie("ll_csrf_token");
    if (csrf) headers.set("X-CSRF-Token", csrf);
  }
  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers,
    credentials: "include",
    cache: "no-store",
  });
  if (!res.ok) {
    try {
      const body = (await res.json()) as {
        error?: { code?: string; message?: string };
      };
      throw new ApiError(res.status, body.error?.code ?? "REQUEST_FAILED", body.error?.message ?? "Request failed.");
    } catch (e) {
      if (e instanceof ApiError) throw e;
      throw new ApiError(res.status, "REQUEST_FAILED", "Request failed.");
    }
  }
  return (await res.json()) as T;
}

export interface InvoiceRecord {
  id: string;
  invoice_number: string;
  status: string;
  invoice_date: string;
  due_date: string | null;
  customer_name: string;
  customer_phone: string | null;
  tax_enabled: boolean;
  tax_label: string | null;
  tax_rate_percent: string;
  subtotal: string;
  discount_amount: string;
  tax_amount: string;
  total_amount: string;
  amount_paid: string;
  amount_due: string;
  items: Array<{ id: string; description: string; quantity: number; unit_price: string; line_total: string }>;
  payments: Array<{ id: string; amount: string; method: string; reference: string | null; paid_at: string }>;
}

export interface InvoiceSummary {
  total_invoices: number;
  paid_invoices: number;
  unpaid_invoices: number;
  overdue_invoices: number;
  total_invoiced: string;
  total_received: string;
  outstanding_amount: string;
}

export interface SubscriptionPlanItem {
  id: string;
  code: string;
  name: string;
  description: string | null;
  price_monthly_inr: string;
  entitlements: Record<string, number | boolean | null>;
}

export interface SubscriptionInfo {
  status: string;
  plan: { code: string; name: string; price_monthly_inr: string } | null;
  entitlements: Record<string, number | boolean | null>;
  usage: { products_count: number; staff_count: number; ai_requests_this_month: number };
  current_period_end: string | null;
  grace_period_end: string | null;
  cancel_at_period_end: boolean;
  payment_gateway_configured: boolean;
  payment_provider: string;
}

export interface BillingHistoryData {
  receipts: Array<{ id: string; receipt_number: string; plan_name: string; amount_inr: string; status: string; period_label: string | null; issued_at: string }>;
  transactions: Array<{ id: string; provider: string; provider_order_id: string; amount_inr: string; status: string; is_test_mode: boolean; created_at: string }>;
}

export interface AdminBillingOverview {
  total_subscriptions: number;
  active_paid_subscriptions: number;
  free_users: number;
  cancellations: number;
  failed_payments: number;
  estimated_mrr_inr: string;
  plan_distribution: Record<string, number>;
}

export const invoicesApi = {
  summary: () => call<{ data: InvoiceSummary }>("/invoices/summary"),
  list: (search?: string, status?: string) => {
    const qs = new URLSearchParams();
    if (search) qs.set("search", search);
    if (status) qs.set("status", status);
    const q = qs.toString();
    return call<{ data: InvoiceRecord[] }>(`/invoices${q ? `?${q}` : ""}`);
  },
  create: (payload: Record<string, unknown>) =>
    call<{ data: InvoiceRecord }>("/invoices", { method: "POST", body: JSON.stringify(payload) }),
  fromOrder: (orderId: string, payload: Record<string, unknown>) =>
    call<{ data: InvoiceRecord }>(`/invoices/from-order/${orderId}`, { method: "POST", body: JSON.stringify(payload) }),
  recordPayment: (invoiceId: string, payload: { amount: number; method: string; reference?: string }) =>
    call<{ data: InvoiceRecord }>(`/invoices/${invoiceId}/payments`, { method: "POST", body: JSON.stringify(payload) }),
  cancel: (invoiceId: string) =>
    call<{ data: InvoiceRecord }>(`/invoices/${invoiceId}/cancel`, { method: "POST" }),
  pdfUrl: (invoiceId: string) => `${API_BASE_URL}/invoices/${invoiceId}/pdf`,
};

export const billingApi = {
  listPlans: () => call<{ data: SubscriptionPlanItem[]; meta: { note: string } }>("/billing/plans"),
  subscription: () => call<{ data: SubscriptionInfo }>("/billing/subscription"),
  checkout: (plan_code: string) =>
    call<{ data: { requires_payment: boolean; activated?: boolean; provider_order_id?: string; amount_paise?: number; key_id?: string; is_test_mode?: boolean; plan_name?: string } }>("/billing/checkout", {
      method: "POST",
      body: JSON.stringify({ plan_code }),
    }),
  cancel: () => call("/billing/cancel", { method: "POST" }),
  history: () => call<{ data: BillingHistoryData }>("/billing/history"),
};

export const adminBillingApi = {
  overview: () => call<{ data: AdminBillingOverview }>("/admin/billing"),
  updatePlan: (planId: string, payload: { price_monthly_inr?: number; max_products?: number; monthly_ai_requests?: number }) =>
    call(`/admin/plans/${planId}`, { method: "PATCH", body: JSON.stringify(payload) }),
};
