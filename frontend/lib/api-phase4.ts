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
      throw new ApiError(
        res.status,
        body.error?.code ?? "REQUEST_FAILED",
        body.error?.message ?? "Request failed."
      );
    } catch (e) {
      if (e instanceof ApiError) throw e;
      throw new ApiError(res.status, "REQUEST_FAILED", "Request failed.");
    }
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export interface InventoryItem {
  product_id: string;
  name: string;
  sku: string | null;
  status: string;
  stock_quantity: number;
  low_stock_threshold: number;
  stock_state: "healthy" | "low_stock" | "out_of_stock";
  opening_stock: number;
  reorder_quantity: number;
  allow_negative_stock: boolean;
  supplier_name: string | null;
  supplier_phone: string | null;
}

export interface StockMovement {
  id: string;
  product_id: string;
  product_name: string;
  movement_type: string;
  previous_quantity: number;
  quantity_change: number;
  new_quantity: number;
  reason: string | null;
  created_at: string;
}

export interface ForecastItem {
  product_id: string;
  name: string;
  current_stock: number;
  units_sold_period: number;
  avg_daily_demand: number;
  estimated_days_of_stock: number | null;
  suggested_reorder_qty: number;
  velocity: "fast_moving" | "steady" | "slow_moving" | "insufficient_data";
  confidence: "medium" | "low";
  explanation: string;
}

export interface AnalyticsOverview {
  range_label: string;
  timezone: string;
  metrics: {
    gross_sales: string;
    discounts: string;
    refunds: string;
    net_sales: string;
    total_orders: number;
    non_cancelled_orders: number;
    completed_orders: number;
    pending_orders: number;
    cancelled_orders: number;
    average_order_value: string;
    total_enquiries: number;
    converted_enquiries: number;
    enquiry_conversion_rate: number;
    new_customers: number;
    returning_customer_pct: number;
  };
  orders_by_status: Record<string, number>;
  daily_sales: Array<{ date: string; net_sales: string }>;
  top_products: Array<{ product_id: string | null; name: string; units_sold: number; revenue: string }>;
  low_performing_products: Array<{ product_id: string; name: string; units_sold: number; revenue: string }>;
  category_performance: Array<{ category: string; revenue: string }>;
  customer_sources: Array<{ source: string; count: number }>;
}

export interface BusinessInsightItem {
  id: string;
  insight_key: string;
  title: string;
  explanation: string;
  recommendation: string;
  date_range_label: string;
  supporting_metric: Record<string, unknown> | null;
  source: string;
  status: "active" | "useful" | "dismissed";
  created_at: string;
}

export interface AppNotification {
  id: string;
  category: string;
  title: string;
  body: string;
  is_read: boolean;
  created_at: string;
}

export interface AIStatus {
  provider: string;
  configured: boolean;
  model: string | null;
  monthly_used: number;
  monthly_limit: number;
}

export interface AIDraft {
  id: string;
  title: string | null;
  content_type: string;
  platform: string;
  tone: string;
  language: "en" | "mr" | "hi";
  content_text: string;
  provider: string;
  created_at: string;
}

export interface FestivalEntry {
  id: string;
  slug: string;
  name_en: string;
  name_mr: string;
  name_hi: string;
  typical_month: number;
  configured_date: string | null;
  is_date_verified: boolean;
  is_lunar_calendar: boolean;
  campaign_idea_en: string;
  campaign_idea_mr: string;
  campaign_idea_hi: string;
}

export interface AdminOverview {
  total_businesses: number;
  total_users: number;
  ai_requests_total: number;
  ai_requests_failed: number;
  generated_marketing_drafts: number;
  inventory_movements_total: number;
  database_health: { status: string; message: string };
}

export const inventoryApi = {
  list: async (alert?: string) => {
    const qs = alert ? `?alert=${encodeURIComponent(alert)}` : "";
    return call<{ data: InventoryItem[]; meta: { total_products: number; low_stock_count: number; out_of_stock_count: number } }>(`/inventory${qs}`);
  },
  adjust: (payload: {
    product_id: string;
    quantity_change: number;
    movement_type: string;
    reason?: string;
  }) => call<{ data: StockMovement }>("/inventory/adjust", { method: "POST", body: JSON.stringify(payload) }),
  movements: (limit = 50) => call<{ data: StockMovement[] }>(`/inventory/movements?limit=${limit}`),
  forecast: (days = 30) =>
    call<{ data: ForecastItem[]; meta: { historical_days: number; method: string; disclaimer: string } }>(`/inventory/forecast?days=${days}`),
};

export const analyticsApi = {
  overview: (preset = "last_30d", dateFrom?: string, dateTo?: string) => {
    const qs = new URLSearchParams({ preset });
    if (preset === "custom" && dateFrom && dateTo) {
      qs.set("date_from", dateFrom);
      qs.set("date_to", dateTo);
    }
    return call<{ data: AnalyticsOverview }>(`/analytics/overview?${qs.toString()}`);
  },
  csvUrl: (preset = "last_30d", dateFrom?: string, dateTo?: string) => {
    const qs = new URLSearchParams({ preset });
    if (preset === "custom" && dateFrom && dateTo) {
      qs.set("date_from", dateFrom);
      qs.set("date_to", dateTo);
    }
    return `${API_BASE_URL}/analytics/export-csv?${qs.toString()}`;
  },
};

export const insightsApi = {
  list: () => call<{ data: BusinessInsightItem[] }>("/insights"),
  generate: () => call<{ data: BusinessInsightItem[] }>("/insights/generate", { method: "POST" }),
  updateStatus: (id: string, status: "useful" | "dismissed") =>
    call<{ data: { id: string; status: string } }>(`/insights/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ status }),
    }),
};

export const notificationsApi = {
  list: (category?: string, unreadOnly = false) => {
    const qs = new URLSearchParams();
    if (category) qs.set("category", category);
    if (unreadOnly) qs.set("unread_only", "true");
    const q = qs.toString();
    return call<{ data: AppNotification[]; meta: { unread_count: number } }>(`/notifications${q ? `?${q}` : ""}`);
  },
  markRead: (id: string) => call(`/notifications/${id}/read`, { method: "PATCH" }),
  dismiss: (id: string) => call(`/notifications/${id}/dismiss`, { method: "PATCH" }),
  markAllRead: () => call("/notifications/read-all", { method: "POST" }),
};

export const aiApi = {
  status: () => call<{ data: AIStatus }>("/ai/status"),
  ask: (question: string, language: "en" | "mr" | "hi") =>
    call<{ data: { answer: string; provider: string; model: string; context_metrics_snapshot: Record<string, unknown> } }>(
      "/ai/assistant",
      { method: "POST", body: JSON.stringify({ question, language }) }
    ),
  generateMarketing: (payload: {
    content_type: string;
    platform: string;
    tone: string;
    language: "en" | "mr" | "hi";
    product_id?: string | null;
    extra_instructions?: string;
  }) => call<{ data: AIDraft }>("/ai/marketing/generate", { method: "POST", body: JSON.stringify(payload) }),
  listDrafts: () => call<{ data: AIDraft[] }>("/ai/drafts"),
  updateDraft: (id: string, content_text: string, title?: string) =>
    call<{ data: AIDraft }>(`/ai/drafts/${id}`, {
      method: "PATCH",
      body: JSON.stringify({ content_text, title }),
    }),
  deleteDraft: (id: string) => call<void>(`/ai/drafts/${id}`, { method: "DELETE" }),
  listFestivals: () => call<{ data: FestivalEntry[] }>("/ai/festivals"),
  createCampaign: (payload: {
    title: string;
    occasion?: string;
    language: "en" | "mr" | "hi";
    platform: string;
    message_draft: string;
  }) => call("/ai/campaigns", { method: "POST", body: JSON.stringify(payload) }),
};

export const adminApi = {
  overview: () => call<{ data: AdminOverview }>("/admin/overview"),
};
