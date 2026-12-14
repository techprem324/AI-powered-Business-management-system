export interface User { id: number; name: string; email: string; role: 'admin' | 'cashier'; is_active: boolean; created_at: string; }
export interface Supplier { id: number; name: string; contact_name: string; email: string; lead_time_days: number; product_count: number; }
export interface Customer { id: number; code: string; name: string; segment: 'Consumer' | 'Corporate' | 'Home Office'; loyalty_points: number; }
export interface ProductItem {
  id: number; sku: string; name: string; category: string; sub_category: string;
  selling_price: number; cost_price?: number; margin_percent?: number;
  current_stock: number; reorder_level: number; safety_stock: number; avg_daily_demand: number;
  days_of_cover: number | null; suggested_order_qty: number; status: 'ok' | 'low' | 'out';
  supplier_id: number; supplier_name: string; lead_time_days: number; is_active: boolean;
}
export interface InvoiceItem {
  id: number; product_id: number; product_name: string; sku: string; category: string;
  quantity: number; unit_price: number; unit_cost?: number; discount_percent: number;
  tax_rate: number; line_total: number; tax_amount: number; line_profit?: number;
}
export interface Invoice {
  id: number; invoice_number: string; cashier_id: number; cashier_name: string;
  customer_id: number | null; customer_name: string; segment: string; region: string;
  subtotal: number; discount: number; tax: number; total: number; profit?: number;
  payment_mode: string; created_at: string; items: InvoiceItem[];
}
export interface StockMovement {
  id: number; product_id: number; product_name: string; sku: string;
  change_qty: number; balance_after: number; reason: string; invoice_id: number | null;
  user_name: string; note: string | null; created_at: string;
}
