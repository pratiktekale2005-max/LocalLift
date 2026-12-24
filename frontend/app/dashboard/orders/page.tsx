"use client";

import { AlertCircle, CheckCircle2, Loader2, Plus } from "lucide-react";
import { useCallback, useEffect, useState, type FormEvent } from "react";

import { DashboardShell } from "@/components/dashboard/dashboard-shell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Select, Textarea } from "@/components/ui/input";
import { ApiError, ordersApi, productsApi, type Order, type Product } from "@/lib/api";

export default function OrdersPage() {
  const [orders, setOrders] = useState<Order[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [statusFilter, setStatusFilter] = useState("");
  const [loading, setLoading] = useState(true);
  const [showForm, setShowForm] = useState(false);
  const [customerName, setCustomerName] = useState("");
  const [customerPhone, setCustomerPhone] = useState("");
  const [customerAddress, setCustomerAddress] = useState("");
  const [selectedProductId, setSelectedProductId] = useState("");
  const [quantity, setQuantity] = useState("1");
  const [discountAmount, setDiscountAmount] = useState("0");
  const [notes, setNotes] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ordRes, prodRes] = await Promise.all([
        ordersApi.list({ status: statusFilter || undefined }),
        productsApi.list({ status: "active", page_size: 100 }),
      ]);
      setOrders(ordRes.data);
      setProducts(prodRes.data);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to load orders.");
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleCreateOrder = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setFeedback(null);
    if (!selectedProductId) {
      setError("Please select an active product.");
      return;
    }
    try {
      const created = await ordersApi.create({
        customer_name: customerName,
        customer_phone: customerPhone,
        customer_address: customerAddress || undefined,
        discount_amount: Number(discountAmount) || 0,
        notes: notes || undefined,
        items: [{ product_id: selectedProductId, quantity: Math.max(1, Number(quantity) || 1) }],
      });
      setCustomerName("");
      setCustomerPhone("");
      setCustomerAddress("");
      setSelectedProductId("");
      setQuantity("1");
      setDiscountAmount("0");
      setNotes("");
      setShowForm(false);
      setFeedback(`Order ${created.order_number} created (total ₹${created.total_amount} calculated by server).`);
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not create order.");
    }
  };

  const handleStatusChange = async (orderId: string, status: Order["status"]) => {
    setError(null);
    try {
      await ordersApi.updateStatus(orderId, status);
      setFeedback("Order status updated.");
      await load();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to update order status.");
    }
  };

  return (
    <DashboardShell>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-bold text-navy">Orders</h1>
          <p className="text-sm text-text-secondary">
            Enquiry &amp; manual order tracking records. Online payments are not enabled in this phase.
          </p>
        </div>
        <Button onClick={() => setShowForm((prev) => !prev)}>
          <Plus className="h-4 w-4" />
          {showForm ? "Close Form" : "Create Order"}
        </Button>
      </div>

      <div className="rounded-2xl border border-warning/30 bg-warning-soft px-4 py-2.5 text-xs text-warning">
        Note: Orders shown here are manual/enquiry-management records — they do not represent verified online gateway payments. Prices and totals are calculated authoritatively on the backend.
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

      {showForm && (
        <Card>
          <form onSubmit={handleCreateOrder} className="grid gap-4 sm:grid-cols-2">
            <Input required placeholder="Customer name *" value={customerName} onChange={(e) => setCustomerName(e.target.value)} />
            <Input required placeholder="Customer phone *" value={customerPhone} onChange={(e) => setCustomerPhone(e.target.value)} />
            <div className="sm:col-span-2">
              <Input placeholder="Delivery address (optional)" value={customerAddress} onChange={(e) => setCustomerAddress(e.target.value)} />
            </div>
            <Select required value={selectedProductId} onChange={(e) => setSelectedProductId(e.target.value)}>
              <option value="">Select product *</option>
              {products.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name} — ₹{p.price}
                </option>
              ))}
            </Select>
            <div className="grid grid-cols-2 gap-3">
              <Input type="number" min="1" required placeholder="Qty" value={quantity} onChange={(e) => setQuantity(e.target.value)} />
              <Input type="number" min="0" step="0.01" placeholder="Discount ₹" value={discountAmount} onChange={(e) => setDiscountAmount(e.target.value)} />
            </div>
            <div className="sm:col-span-2">
              <Textarea placeholder="Order notes (optional)" value={notes} onChange={(e) => setNotes(e.target.value)} />
            </div>
            <div className="flex gap-2 sm:col-span-2">
              <Button type="submit">Create Order</Button>
              <Button type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="p-4">
        <Select className="max-w-xs" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All order statuses</option>
          <option value="pending">Pending</option>
          <option value="confirmed">Confirmed</option>
          <option value="processing">Processing</option>
          <option value="ready">Ready</option>
          <option value="completed">Completed</option>
          <option value="cancelled">Cancelled</option>
        </Select>
      </Card>

      {loading ? (
        <div className="flex justify-center py-12"><Loader2 className="h-6 w-6 animate-spin text-primary" /></div>
      ) : orders.length === 0 ? (
        <Card className="py-12 text-center">
          <p className="text-base font-semibold text-navy">No orders yet</p>
          <p className="mt-1 text-sm text-text-secondary">Create an order manually or convert a customer enquiry.</p>
        </Card>
      ) : (
        <div className="space-y-3">
          {orders.map((order) => (
            <Card key={order.id} className="p-5">
              <div className="flex flex-col justify-between gap-4 md:flex-row md:items-start">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <h3 className="text-sm font-bold text-navy">{order.order_number}</h3>
                    <Badge variant={order.status === "completed" ? "success" : order.status === "cancelled" ? "neutral" : "primary"}>
                      {order.status}
                    </Badge>
                    <span className="text-sm font-bold text-primary">₹{order.total_amount}</span>
                  </div>
                  <p className="mt-1 text-xs text-text-secondary">
                    {order.customer_name} · {order.customer_phone}
                  </p>
                  {order.items.length > 0 && (
                    <ul className="mt-2 space-y-1 text-xs text-navy">
                      {order.items.map((item) => (
                        <li key={item.id}>
                          {item.product_name_snapshot} × {item.quantity} @ ₹{item.unit_price_snapshot} = ₹{item.line_total}
                        </li>
                      ))}
                    </ul>
                  )}
                </div>

                <Select
                  className="h-9 w-40 text-xs"
                  value={order.status}
                  onChange={(e) => void handleStatusChange(order.id, e.target.value as Order["status"])}
                >
                  <option value="pending">Pending</option>
                  <option value="confirmed">Confirmed</option>
                  <option value="processing">Processing</option>
                  <option value="ready">Ready</option>
                  <option value="completed">Completed</option>
                  <option value="cancelled">Cancelled</option>
                </Select>
              </div>
            </Card>
          ))}
        </div>
      )}
    </DashboardShell>
  );
}
