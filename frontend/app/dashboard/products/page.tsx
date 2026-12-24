"use client";

import {
  AlertCircle,
  CheckCircle2,
  Loader2,
  Pencil,
  Plus,
  Search,
  Star,
  Trash2,
  Upload,
} from "lucide-react";
import { useCallback, useEffect, useState, type ChangeEvent, type FormEvent } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import {
  ApiError,
  productsApi,
  resolveBackendAssetUrl,
  type Product,
  type ProductCategory,
} from "@/lib/api";

interface ProductFormState {
  id: string | null;
  name: string;
  description: string;
  category_id: string;
  price: string;
  original_price: string;
  sku: string;
  stock_quantity: string;
  status: "active" | "draft" | "out_of_stock";
  is_featured: boolean;
}

const emptyForm: ProductFormState = {
  id: null,
  name: "",
  description: "",
  category_id: "",
  price: "",
  original_price: "",
  sku: "",
  stock_quantity: "0",
  status: "active",
  is_featured: false,
};

export default function ProductsPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<ProductCategory[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [sortBy, setSortBy] = useState("created_at:desc");
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<ProductFormState>(emptyForm);
  const [saving, setSaving] = useState(false);
  const [newCategoryName, setNewCategoryName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    const [sb, sd] = sortBy.split(":");
    try {
      const [prodRes, catRes] = await Promise.all([
        productsApi.list({
          search: search || undefined,
          status: statusFilter || undefined,
          category_id: categoryFilter || undefined,
          sort_by: sb,
          sort_dir: sd,
          page_size: 50,
        }),
        productsApi.listCategories(),
      ]);
      setProducts(prodRes.data);
      setCategories(catRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load products.");
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, categoryFilter, sortBy]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleSave = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setError(null);
    setFeedback(null);
    try {
      const payload = {
        name: form.name.trim(),
        description: form.description.trim() || undefined,
        category_id: form.category_id || null,
        price: Number(form.price),
        original_price: form.original_price ? Number(form.original_price) : null,
        sku: form.sku.trim() || null,
        stock_quantity: Number(form.stock_quantity) || 0,
        status: form.status,
        is_featured: form.is_featured,
      };
      if (Number.isNaN(payload.price) || payload.price < 0) {
        throw new ApiError(400, "INVALID_PRICE", "Enter a valid non-negative price.");
      }
      if (form.id) {
        await productsApi.update(form.id, payload);
        setFeedback("Product updated.");
      } else {
        await productsApi.create(payload);
        setFeedback("Product added to catalogue.");
      }
      setShowForm(false);
      setForm(emptyForm);
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save product.");
    } finally {
      setSaving(false);
    }
  };

  const handleDelete = async (product: Product) => {
    if (!window.confirm(`Delete "${product.name}"? This cannot be undone.`)) return;
    setError(null);
    try {
      await productsApi.remove(product.id);
      setFeedback("Product deleted.");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not delete product.");
    }
  };

  const handleImageUpload = async (productId: string, e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setError(null);
    try {
      await productsApi.uploadImage(productId, file);
      setFeedback("Product image uploaded.");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Image upload failed.");
    }
  };

  const handleAddCategory = async () => {
    if (!newCategoryName.trim()) return;
    setError(null);
    try {
      await productsApi.createCategory(newCategoryName.trim());
      setNewCategoryName("");
      setFeedback("Category added.");
      await loadData();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not add category.");
    }
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Product Catalogue</h1>
          <p className="text-sm text-text-secondary">
            Manage items, prices, stock, categories, and product photos for your storefront.
          </p>
        </div>
        <Button
          onClick={() => {
            setForm(emptyForm);
            setShowForm((prev) => !prev);
          }}
        >
          <Plus className="h-4 w-4" />
          {showForm ? "Close Form" : "Add Product"}
        </Button>
      </div>

      {error && (
        <div role="alert" className="flex items-center gap-2 rounded-xl border border-error/25 bg-error-soft p-3 text-sm text-error">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}
      {feedback && (
        <div className="flex items-center gap-2 rounded-xl border border-success/25 bg-success-soft p-3 text-sm text-success">
          <CheckCircle2 className="h-4 w-4 shrink-0" />
          <span>{feedback}</span>
        </div>
      )}

      {/* Quick Category Bar */}
      <Card className="p-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold text-navy">Product Categories:</span>
          {categories.map((cat) => (
            <Badge key={cat.id} variant="neutral">{cat.name}</Badge>
          ))}
          <div className="ml-auto flex items-center gap-2">
            <Input
              className="h-9 w-44 text-xs"
              placeholder="New category..."
              value={newCategoryName}
              onChange={(e) => setNewCategoryName(e.target.value)}
            />
            <Button size="sm" variant="outline" onClick={() => void handleAddCategory()}>
              Add
            </Button>
          </div>
        </div>
      </Card>

      {showForm && (
        <Card>
          <h2 className="text-lg font-semibold text-navy">
            {form.id ? "Edit Product" : "New Product"}
          </h2>
          <form onSubmit={handleSave} className="mt-4 grid gap-4 sm:grid-cols-2">
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-navy">Product name *</label>
              <Input
                required
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
                placeholder="e.g., Homemade Kolhapuri Masala 250g"
              />
            </div>
            <div className="sm:col-span-2">
              <label className="mb-1 block text-xs font-medium text-navy">Description</label>
              <Textarea
                value={form.description}
                onChange={(e) => setForm({ ...form, description: e.target.value })}
                placeholder="Key product details, weight, packaging..."
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-navy">Selling price (₹) *</label>
              <Input
                required
                type="number"
                step="0.01"
                min="0"
                value={form.price}
                onChange={(e) => setForm({ ...form, price: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-navy">Original price / MRP (₹)</label>
              <Input
                type="number"
                step="0.01"
                min="0"
                value={form.original_price}
                onChange={(e) => setForm({ ...form, original_price: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-navy">Category</label>
              <Select
                value={form.category_id}
                onChange={(e) => setForm({ ...form, category_id: e.target.value })}
              >
                <option value="">Uncategorised</option>
                {categories.map((cat) => (
                  <option key={cat.id} value={cat.id}>{cat.name}</option>
                ))}
              </Select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-navy">SKU / Product code</label>
              <Input
                value={form.sku}
                onChange={(e) => setForm({ ...form, sku: e.target.value })}
                placeholder="Optional unique code"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-navy">Stock quantity</label>
              <Input
                type="number"
                min="0"
                value={form.stock_quantity}
                onChange={(e) => setForm({ ...form, stock_quantity: e.target.value })}
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-navy">Status</label>
              <Select
                value={form.status}
                onChange={(e) =>
                  setForm({
                    ...form,
                    status: e.target.value as ProductFormState["status"],
                  })
                }
              >
                <option value="active">Active</option>
                <option value="draft">Draft (hidden)</option>
                <option value="out_of_stock">Out of Stock</option>
              </Select>
            </div>
            <label className="flex items-center gap-2 text-sm text-navy sm:col-span-2">
              <input
                type="checkbox"
                checked={form.is_featured}
                onChange={(e) => setForm({ ...form, is_featured: e.target.checked })}
              />
              Mark as Featured product on storefront
            </label>
            <div className="flex gap-2 sm:col-span-2">
              <Button type="submit" disabled={saving}>
                {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                {form.id ? "Update Product" : "Save Product"}
              </Button>
              <Button type="button" variant="outline" onClick={() => setShowForm(false)}>
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      {/* Search & Filters */}
      <Card className="p-4">
        <div className="grid gap-3 sm:grid-cols-4">
          <div className="relative">
            <Search className="pointer-events-none absolute left-3 top-3 h-4 w-4 text-slate-400" />
            <Input
              className="pl-9"
              placeholder="Search name or SKU..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <Select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)}>
            <option value="">All categories</option>
            {categories.map((cat) => (
              <option key={cat.id} value={cat.id}>{cat.name}</option>
            ))}
          </Select>
          <Select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
            <option value="">All statuses</option>
            <option value="active">Active</option>
            <option value="draft">Draft</option>
            <option value="out_of_stock">Out of Stock</option>
          </Select>
          <Select value={sortBy} onChange={(e) => setSortBy(e.target.value)}>
            <option value="created_at:desc">Newest first</option>
            <option value="price:asc">Price: Low to High</option>
            <option value="price:desc">Price: High to Low</option>
          </Select>
        </div>
      </Card>

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : products.length === 0 ? (
        <Card className="py-12 text-center">
          <p className="text-base font-semibold text-navy">No products yet</p>
          <p className="mt-1 text-sm text-text-secondary">Add your first product to showcase it on your digital storefront.</p>
        </Card>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {products.map((product) => {
            const imgSrc = resolveBackendAssetUrl(product.primary_image_url);
            return (
              <Card key={product.id} className="flex flex-col p-4">
                <div className="relative mb-3 flex h-40 items-center justify-center overflow-hidden rounded-xl bg-surface-muted">
                  {imgSrc ? (
                    // eslint-disable-next-line @next/next/no-img-element
                    <img src={imgSrc} alt={product.name} className="h-full w-full object-cover" />
                  ) : (
                    <span className="text-xs text-text-secondary">No photo</span>
                  )}
                  {product.is_featured && (
                    <span className="absolute left-2 top-2 inline-flex items-center gap-1 rounded-full bg-warning-soft px-2 py-0.5 text-[10px] font-semibold text-warning">
                      <Star className="h-3 w-3" /> Featured
                    </span>
                  )}
                </div>

                <div className="flex items-start justify-between gap-2">
                  <h3 className="text-sm font-semibold text-navy">{product.name}</h3>
                  <Badge variant={product.status === "active" ? "success" : product.status === "draft" ? "neutral" : "warning"}>
                    {product.status.replaceAll("_", " ")}
                  </Badge>
                </div>
                <p className="mt-1 text-xs text-text-secondary">
                  {product.category?.name ?? "Uncategorised"} · Stock: {product.stock_quantity}
                </p>
                <p className="mt-2 text-lg font-bold text-navy">
                  ₹{product.price}{" "}
                  {product.original_price && (
                    <span className="text-xs font-normal text-text-secondary line-through">
                      ₹{product.original_price}
                    </span>
                  )}
                </p>

                <div className="mt-auto flex flex-wrap items-center gap-2 pt-4">
                  <label className="inline-flex h-9 cursor-pointer items-center gap-1.5 rounded-xl border border-border-subtle px-3 text-xs font-medium text-navy hover:bg-surface-muted">
                    <Upload className="h-3.5 w-3.5 text-primary" />
                    Photo
                    <input
                      type="file"
                      accept="image/png,image/jpeg,image/webp"
                      className="sr-only"
                      onChange={(e) => void handleImageUpload(product.id, e)}
                    />
                  </label>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => {
                      setForm({
                        id: product.id,
                        name: product.name,
                        description: product.description ?? "",
                        category_id: product.category_id ?? "",
                        price: product.price,
                        original_price: product.original_price ?? "",
                        sku: product.sku ?? "",
                        stock_quantity: String(product.stock_quantity),
                        status: product.status,
                        is_featured: product.is_featured,
                      });
                      setShowForm(true);
                    }}
                  >
                    <Pencil className="h-3.5 w-3.5" />
                  </Button>
                  <Button size="sm" variant="ghost" onClick={() => void handleDelete(product)}>
                    <Trash2 className="h-3.5 w-3.5 text-error" />
                  </Button>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </DashboardShell>
  );
}
