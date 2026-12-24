const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000/api/v1";

export interface HealthResponse {
  data: {
    service: string;
    status: string;
    environment: string;
    timestamp: string;
    database: {
      status: "connected" | "not_configured" | "unreachable";
      message: string;
    };
    ai_provider: {
      provider: string;
      configured: boolean;
    };
    storage_provider: string;
  };
}

export interface PageMeta {
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface PaginatedResult<T> {
  data: T[];
  meta: PageMeta;
}

export interface UserProfile {
  id: string;
  email: string;
  phone: string | null;
  full_name: string;
  platform_role: "user" | "super_admin";
  preferred_language: "en" | "mr" | "hi";
  email_verified: boolean;
  is_active: boolean;
  last_login_at: string | null;
  created_at: string;
}

export interface MembershipSummary {
  business_id: string;
  business_name: string;
  business_slug: string;
  role: "owner" | "staff";
  is_active: boolean;
}

export interface AuthMeData {
  user: UserProfile;
  memberships: MembershipSummary[];
  needs_onboarding: boolean;
}

export interface BusinessCategory {
  id: string;
  slug: string;
  name_en: string;
  name_mr: string;
  name_hi: string;
  sort_order: number;
}

export interface BusinessProfile {
  id: string;
  category_id: string;
  name: string;
  slug: string;
  description: string | null;
  logo_url: string | null;
  cover_image_url: string | null;
  phone: string | null;
  whatsapp_number: string | null;
  email: string | null;
  address: string | null;
  city: string | null;
  state: string | null;
  pincode: string | null;
  gstin: string | null;
  is_public: boolean;
  is_indexed: boolean;
  status: string;
  created_at: string;
  updated_at: string;
  category: BusinessCategory | null;
  member_role: string | null;
}

export interface ProductCategory {
  id: string;
  business_id: string;
  name: string;
  slug: string;
  sort_order: number;
  created_at: string;
}

export interface ProductImage {
  id: string;
  product_id: string;
  image_url: string;
  alt_text: string | null;
  sort_order: number;
  is_primary: boolean;
  created_at: string;
}

export interface Product {
  id: string;
  business_id: string;
  category_id: string | null;
  name: string;
  description: string | null;
  price: string;
  original_price: string | null;
  sku: string | null;
  stock_quantity: number;
  low_stock_threshold: number;
  status: "active" | "draft" | "out_of_stock";
  is_featured: boolean;
  primary_image_url: string | null;
  created_at: string;
  updated_at: string;
  category: ProductCategory | null;
  images: ProductImage[];
}

export interface CustomerConsent {
  id: string;
  purpose: "enquiry_response" | "order_updates" | "marketing";
  granted: boolean;
  source: string;
  note: string | null;
  recorded_at: string;
  withdrawn_at: string | null;
}

export interface Customer {
  id: string;
  business_id: string;
  name: string;
  phone: string;
  email: string | null;
  address: string | null;
  city: string | null;
  source: string;
  status: "lead" | "active" | "inactive" | "anonymised";
  notes: string | null;
  last_interaction_at: string | null;
  is_anonymised: boolean;
  created_at: string;
  updated_at: string;
  consents: CustomerConsent[];
  marketing_consent_active: boolean;
}

export interface Enquiry {
  id: string;
  business_id: string;
  customer_id: string | null;
  product_id: string | null;
  assigned_to_user_id: string | null;
  converted_order_id: string | null;
  name: string;
  phone: string;
  email: string | null;
  subject: string | null;
  message: string;
  status: "new" | "contacted" | "converted" | "closed";
  source: string;
  internal_notes: string | null;
  consent_contact: boolean;
  consent_marketing: boolean;
  created_at: string;
  updated_at: string;
}

export interface OrderItem {
  id: string;
  product_id: string | null;
  product_name_snapshot: string;
  unit_price_snapshot: string;
  quantity: number;
  line_total: string;
}

export interface Order {
  id: string;
  business_id: string;
  customer_id: string | null;
  enquiry_id: string | null;
  order_number: string;
  status: "pending" | "confirmed" | "processing" | "ready" | "completed" | "cancelled";
  customer_name: string;
  customer_phone: string;
  customer_address: string | null;
  subtotal: string;
  discount_amount: string;
  total_amount: string;
  payment_mode: string;
  notes: string | null;
  created_at: string;
  updated_at: string;
  items: OrderItem[];
}

export interface StorefrontSettings {
  id: string;
  business_id: string;
  headline: string | null;
  banner_url: string | null;
  primary_color: string;
  custom_domain: string | null;
  domain_verified: boolean;
  show_prices: boolean;
  show_address: boolean;
  show_hours: boolean;
  enable_enquiries: boolean;
  seo_title: string | null;
  seo_description: string | null;
  operating_hours: Record<string, string> | null;
  social_links: Record<string, string> | null;
}

export interface PublicProduct {
  id: string;
  name: string;
  description: string | null;
  price: string | null;
  original_price: string | null;
  stock_quantity: number;
  status: string;
  is_featured: boolean;
  primary_image_url: string | null;
  category_id: string | null;
  category_name: string | null;
  images: ProductImage[];
  whatsapp_url: string | null;
}

export interface PublicStorefront {
  business_id: string;
  slug: string;
  name: string;
  description: string | null;
  logo_url: string | null;
  category_name_en: string | null;
  category_name_mr: string | null;
  category_name_hi: string | null;
  phone: string | null;
  whatsapp_number: string | null;
  whatsapp_url: string | null;
  address: string | null;
  city: string | null;
  state: string | null;
  pincode: string | null;
  operating_hours: Record<string, string> | null;
  social_links: Record<string, string> | null;
  is_indexed: boolean;
  headline: string | null;
  primary_color: string;
  show_prices: boolean;
  show_address: boolean;
  show_hours: boolean;
  enable_enquiries: boolean;
  seo_title: string | null;
  seo_description: string | null;
  categories: ProductCategory[];
  featured_products: PublicProduct[];
  products: PublicProduct[];
}

export interface DashboardSummary {
  metrics: {
    total_products: number;
    active_products: number;
    total_customers: number;
    total_enquiries: number;
    new_enquiries: number;
    pending_orders: number;
    completed_orders: number;
    storefront_views: number;
  };
  storefront: {
    slug: string;
    is_public: boolean;
    is_indexed: boolean;
    status: string;
  };
  recent_enquiries: Enquiry[];
  recent_orders: Order[];
}

export class ApiError extends Error {
  status: number;
  code: string;
  details: Array<{ field?: string; message?: string }>;

  constructor(
    status: number,
    code: string,
    message: string,
    details: Array<{ field?: string; message?: string }> = []
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

function getCookieValue(name: string): string | null {
  if (typeof document === "undefined") return null;
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const match = document.cookie.match(new RegExp(`(?:^|; )${escaped}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

function buildHeaders(options: RequestInit, isFormData: boolean): Headers {
  const headers = new Headers(options.headers);
  if (!isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  const method = (options.method ?? "GET").toUpperCase();
  if (!["GET", "HEAD", "OPTIONS"].includes(method)) {
    const csrf = getCookieValue("ll_csrf_token");
    if (csrf && !headers.has("X-CSRF-Token")) {
      headers.set("X-CSRF-Token", csrf);
    }
  }
  return headers;
}

async function parseError(response: Response): Promise<ApiError> {
  try {
    const body = (await response.json()) as {
      error?: {
        code?: string;
        message?: string;
        details?: Array<{ field?: string; message?: string }>;
      };
    };
    return new ApiError(
      response.status,
      body.error?.code ?? "REQUEST_FAILED",
      body.error?.message ?? "Request failed. Please try again.",
      body.error?.details ?? []
    );
  } catch {
    return new ApiError(
      response.status,
      "REQUEST_FAILED",
      "Unable to reach the server. Please check that the backend API is running."
    );
  }
}

async function requestFull<T>(
  path: string,
  options: RequestInit = {},
  allowRefresh = true
): Promise<T> {
  const isFormData = typeof FormData !== "undefined" && options.body instanceof FormData;
  const headers = buildHeaders(options, isFormData);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      headers,
      credentials: "include",
      cache: "no-store",
    });
  } catch {
    throw new ApiError(
      0,
      "NETWORK_ERROR",
      "Cannot connect to LocalLift API. Confirm the backend server is running."
    );
  }

  if (
    response.status === 401 &&
    allowRefresh &&
    !path.startsWith("/auth/login") &&
    !path.startsWith("/auth/register") &&
    !path.startsWith("/auth/refresh")
  ) {
    try {
      const refreshHeaders = buildHeaders({ method: "POST" }, false);
      const refreshRes = await fetch(`${API_BASE_URL}/auth/refresh`, {
        method: "POST",
        headers: refreshHeaders,
        credentials: "include",
        cache: "no-store",
      });
      if (refreshRes.ok) {
        return requestFull<T>(path, options, false);
      }
    } catch {
      // Fall through to original 401 error
    }
  }

  if (!response.ok) {
    throw await parseError(response);
  }

  if (response.status === 204) {
    return undefined as T;
  }

  return (await response.json()) as T;
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  allowRefresh = true
): Promise<T> {
  const json = await requestFull<{ data: T }>(path, options, allowRefresh);
  return json ? json.data : (undefined as T);
}

export function resolveBackendAssetUrl(relativeOrAbsoluteUrl: string | null): string | null {
  if (!relativeOrAbsoluteUrl) return null;
  if (relativeOrAbsoluteUrl.startsWith("http://") || relativeOrAbsoluteUrl.startsWith("https://")) {
    return relativeOrAbsoluteUrl;
  }
  const origin = API_BASE_URL.replace(/\/api\/v1\/?$/, "");
  return `${origin}${relativeOrAbsoluteUrl}`;
}

export async function fetchApiHealth(): Promise<HealthResponse | null> {
  try {
    const response = await fetch(`${API_BASE_URL}/health`, {
      method: "GET",
      cache: "no-store",
      credentials: "include",
    });
    if (!response.ok) return null;
    return (await response.json()) as HealthResponse;
  } catch {
    return null;
  }
}

export const authApi = {
  register: (payload: {
    full_name: string;
    email: string;
    password: string;
    phone?: string;
    preferred_language: "en" | "mr" | "hi";
  }) =>
    request<AuthMeData>("/auth/register", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  login: (payload: { email: string; password: string }) =>
    request<AuthMeData>("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  logout: () => request<{ logged_out: boolean }>("/auth/logout", { method: "POST" }),

  me: () => request<AuthMeData>("/auth/me", { method: "GET" }),

  updateLanguage: (preferred_language: "en" | "mr" | "hi") =>
    request<{ preferred_language: string }>("/auth/language", {
      method: "PATCH",
      body: JSON.stringify({ preferred_language }),
    }),
};

export const businessApi = {
  listCategories: () =>
    request<BusinessCategory[]>("/categories/business", { method: "GET" }, false),

  create: (payload: {
    name: string;
    category_id: string;
    slug?: string;
    description?: string;
    phone?: string;
    whatsapp_number?: string;
    email?: string;
    address?: string;
    city?: string;
    state?: string;
    pincode?: string;
  }) =>
    request<BusinessProfile>("/businesses", {
      method: "POST",
      body: JSON.stringify(payload),
    }),

  getCurrent: () => request<BusinessProfile>("/businesses/current", { method: "GET" }),

  updateCurrent: (payload: Partial<{
    name: string;
    category_id: string;
    description: string;
    phone: string;
    whatsapp_number: string;
    email: string;
    address: string;
    city: string;
    state: string;
    pincode: string;
    gstin: string;
    is_public: boolean;
    is_indexed: boolean;
  }>) =>
    request<BusinessProfile>("/businesses/current", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),

  uploadLogo: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<{ logo_url: string }>("/businesses/current/logo", {
      method: "POST",
      body: formData,
    });
  },
};

export const productsApi = {
  listCategories: () => request<ProductCategory[]>("/categories/products"),
  createCategory: (name: string) =>
    request<ProductCategory>("/categories/products", {
      method: "POST",
      body: JSON.stringify({ name }),
    }),
  deleteCategory: (id: string) =>
    requestFull<void>(`/categories/products/${id}`, { method: "DELETE" }),

  list: (params?: {
    search?: string;
    category_id?: string;
    status?: string;
    sort_by?: string;
    sort_dir?: string;
    page?: number;
    page_size?: number;
  }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.category_id) qs.set("category_id", params.category_id);
    if (params?.status) qs.set("status", params.status);
    if (params?.sort_by) qs.set("sort_by", params.sort_by);
    if (params?.sort_dir) qs.set("sort_dir", params.sort_dir);
    if (params?.page) qs.set("page", String(params.page));
    if (params?.page_size) qs.set("page_size", String(params.page_size));
    const query = qs.toString();
    return requestFull<PaginatedResult<Product>>(`/products${query ? `?${query}` : ""}`);
  },

  create: (payload: {
    name: string;
    description?: string;
    category_id?: string | null;
    price: number;
    original_price?: number | null;
    sku?: string | null;
    stock_quantity: number;
    low_stock_threshold?: number;
    status: "active" | "draft" | "out_of_stock";
    is_featured: boolean;
  }) => request<Product>("/products", { method: "POST", body: JSON.stringify(payload) }),

  update: (id: string, payload: Record<string, unknown>) =>
    request<Product>(`/products/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),

  remove: (id: string) => requestFull<void>(`/products/${id}`, { method: "DELETE" }),

  uploadImage: (productId: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<ProductImage>(`/products/${productId}/images`, {
      method: "POST",
      body: formData,
    });
  },

  deleteImage: (productId: string, imageId: string) =>
    requestFull<void>(`/products/${productId}/images/${imageId}`, { method: "DELETE" }),
};

export const customersApi = {
  list: (params?: { search?: string; status?: string; page?: number }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.status) qs.set("status", params.status);
    if (params?.page) qs.set("page", String(params.page));
    const query = qs.toString();
    return requestFull<PaginatedResult<Customer>>(`/customers${query ? `?${query}` : ""}`);
  },
  create: (payload: {
    name: string;
    phone: string;
    email?: string;
    address?: string;
    city?: string;
    notes?: string;
    status?: "lead" | "active" | "inactive";
    consent_marketing: boolean;
  }) => request<Customer>("/customers", { method: "POST", body: JSON.stringify(payload) }),
  update: (id: string, payload: Record<string, unknown>) =>
    request<Customer>(`/customers/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),
  recordConsent: (id: string, payload: { purpose: "enquiry_response" | "order_updates" | "marketing"; granted: boolean; note?: string }) =>
    request<CustomerConsent>(`/customers/${id}/consents`, { method: "POST", body: JSON.stringify(payload) }),
  anonymise: (id: string) =>
    request<Customer>(`/customers/${id}/anonymise`, { method: "POST" }),
};

export const enquiriesApi = {
  submitPublic: (
    slug: string,
    payload: {
      name: string;
      phone: string;
      email?: string;
      product_id?: string | null;
      subject?: string;
      message: string;
      consent_contact: boolean;
      consent_marketing: boolean;
      website?: string;
    }
  ) =>
    request<{ id: string; status: string; message: string }>(
      `/enquiries/public/${encodeURIComponent(slug)}`,
      { method: "POST", body: JSON.stringify(payload) },
      false
    ),

  list: (params?: { search?: string; status?: string; page?: number }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.status) qs.set("status", params.status);
    if (params?.page) qs.set("page", String(params.page));
    const query = qs.toString();
    return requestFull<PaginatedResult<Enquiry>>(`/enquiries${query ? `?${query}` : ""}`);
  },

  update: (id: string, payload: { status?: string; internal_notes?: string }) =>
    request<Enquiry>(`/enquiries/${id}`, { method: "PATCH", body: JSON.stringify(payload) }),

  convertToOrder: (id: string) =>
    request<Order>(`/enquiries/${id}/convert-order`, { method: "POST" }),
};

export const ordersApi = {
  list: (params?: { search?: string; status?: string; page?: number }) => {
    const qs = new URLSearchParams();
    if (params?.search) qs.set("search", params.search);
    if (params?.status) qs.set("status", params.status);
    if (params?.page) qs.set("page", String(params.page));
    const query = qs.toString();
    return requestFull<PaginatedResult<Order>>(`/orders${query ? `?${query}` : ""}`);
  },
  create: (payload: {
    customer_id?: string | null;
    customer_name: string;
    customer_phone: string;
    customer_address?: string;
    discount_amount?: number;
    notes?: string;
    items: Array<{ product_id: string; quantity: number }>;
  }) => request<Order>("/orders", { method: "POST", body: JSON.stringify(payload) }),
  updateStatus: (id: string, status: Order["status"], notes?: string) =>
    request<Order>(`/orders/${id}/status`, {
      method: "PATCH",
      body: JSON.stringify({ status, notes }),
    }),
};

export const storefrontApi = {
  getSettings: () => request<StorefrontSettings>("/storefront/settings"),
  updateSettings: (payload: Record<string, unknown>) =>
    request<StorefrontSettings>("/storefront/settings", {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  getPublic: (slug: string) =>
    request<PublicStorefront>(`/storefront/public/${encodeURIComponent(slug)}`, { method: "GET" }, false),
  trackEvent: (slug: string, event_type: "storefront_view" | "product_view" | "whatsapp_click" | "call_click", product_id?: string) =>
    request<{ recorded: boolean }>(
      `/storefront/public/${encodeURIComponent(slug)}/events`,
      { method: "POST", body: JSON.stringify({ event_type, product_id }) },
      false
    ).catch(() => undefined),
};

export const dashboardApi = {
  summary: () => request<DashboardSummary>("/dashboard/summary"),
};
