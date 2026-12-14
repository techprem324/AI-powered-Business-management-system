import React, { useEffect, useMemo, useState } from 'react';
import { CreditCard, Minus, Plus, Search, ShoppingCart, Trash2, UserPlus, X } from 'lucide-react';
import { apiFetch, fmtMoney } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Customer, Invoice, ProductItem } from '../types';
import { ReceiptModal } from '../components/ReceiptModal';

interface CartRow { product: ProductItem; quantity: number; extraDiscount: number; }
const TAX_RATES: Record<string, number> = { 'Office Supplies': 0.05, Furniture: 0.08, Technology: 0.10 };

export const BillingPage: React.FC = () => {
  const { user } = useAuth();
  const { notify } = useToast();
  const maxExtra = user?.role === 'admin' ? 20 : 10;

  const [products, setProducts] = useState<ProductItem[]>([]);
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [search, setSearch] = useState('');
  const [category, setCategory] = useState('All');
  const [cart, setCart] = useState<CartRow[]>([]);
  const [customerId, setCustomerId] = useState('');
  const [segment, setSegment] = useState<'Consumer' | 'Corporate' | 'Home Office'>('Consumer');
  const [region, setRegion] = useState<'West' | 'East' | 'Central' | 'South'>('West');
  const [paymentMode, setPaymentMode] = useState<'upi' | 'card' | 'cash' | 'bank_transfer'>('upi');
  const [submitting, setSubmitting] = useState(false);
  const [completedInvoice, setCompletedInvoice] = useState<Invoice | null>(null);
  const [showCustModal, setShowCustModal] = useState(false);
  const [newCustName, setNewCustName] = useState('');
  const [newCustSeg, setNewCustSeg] = useState<'Consumer' | 'Corporate' | 'Home Office'>('Consumer');

  const loadProducts = () => apiFetch<{ items: ProductItem[] }>('/api/products?page_size=200').then((r) => setProducts(r.items));
  useEffect(() => { loadProducts(); apiFetch<Customer[]>('/api/customers').then(setCustomers); }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return products.filter((p) => (category === 'All' || p.category === category) && (!q || p.name.toLowerCase().includes(q) || p.sku.toLowerCase().includes(q)));
  }, [products, search, category]);

  const addToCart = (product: ProductItem) => {
    if (product.current_stock <= 0) return;
    setCart((prev) => {
      const f = prev.find((c) => c.product.id === product.id);
      if (f) {
        if (f.quantity >= product.current_stock) { notify(`Only ${product.current_stock} left for ${product.name}`, 'error'); return prev; }
        return prev.map((c) => (c.product.id === product.id ? { ...c, quantity: c.quantity + 1 } : c));
      }
      return [...prev, { product, quantity: 1, extraDiscount: 0 }];
    });
  };

  const setQty = (pid: number, nextQty: number) => {
    setCart((prev) => prev.map((c) => {
      if (c.product.id !== pid) return c;
      if (nextQty > c.product.current_stock) { notify(`Max stock (${c.product.current_stock}) reached`, 'error'); return { ...c, quantity: c.product.current_stock }; }
      return { ...c, quantity: nextQty };
    }).filter((c) => c.quantity > 0));
  };

  const setExtraDisc = (pid: number, val: number) => {
    const clamped = Math.max(0, Math.min(maxExtra, Number(val) || 0));
    setCart((prev) => prev.map((c) => (c.product.id === pid ? { ...c, extraDiscount: clamped } : c)));
  };

  const bulkRate = (qty: number) => (qty >= 20 ? 0.1 : qty >= 10 ? 0.05 : 0);

  const summary = useMemo(() => {
    let subtotal = 0, discount = 0, tax = 0;
    for (const row of cart) {
      const gross = row.product.selling_price * row.quantity;
      const eff = 1 - (1 - bulkRate(row.quantity)) * (1 - row.extraDiscount / 100);
      const discAmt = gross * eff;
      const net = gross - discAmt;
      subtotal += gross; discount += discAmt; tax += net * (TAX_RATES[row.product.category] ?? 0.08);
    }
    return { subtotal, discount, tax, total: subtotal - discount + tax };
  }, [cart]);

  const handleCheckout = async () => {
    if (cart.length === 0 || submitting) return;
    setSubmitting(true);
    try {
      const inv = await apiFetch<Invoice>('/api/invoices', {
        method: 'POST',
        headers: { 'Idempotency-Key': `pos-${Date.now()}-${Math.random().toString(36).slice(2, 8)}` },
        body: JSON.stringify({
          customer_id: customerId ? Number(customerId) : null, segment, region, payment_mode: paymentMode,
          items: cart.map((c) => ({ product_id: c.product.id, quantity: c.quantity, extra_discount_percent: c.extraDiscount })),
        }),
      });
      setCompletedInvoice(inv); setCart([]); loadProducts();
      notify(`Invoice ${inv.invoice_number} created! Stock updated.`, 'ok');
    } catch (err: any) { notify(err.message || 'Checkout failed', 'error'); }
    finally { setSubmitting(false); }
  };

  const handleAddCustomer = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const created = await apiFetch<Customer>('/api/customers', { method: 'POST', body: JSON.stringify({ name: newCustName, segment: newCustSeg }) });
      setCustomers((p) => [created, ...p]); setCustomerId(String(created.id)); setSegment(created.segment);
      setNewCustName(''); setShowCustModal(false); notify(`Customer ${created.name} added`, 'ok');
    } catch (err: any) { notify(err.message, 'error'); }
  };

  return (
    <div className="page-enter pos-layout">
      <div style={{ display: 'grid', gap: 16 }}>
        <div className="card" style={{ padding: 14, display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center' }}>
          <div style={{ position: 'relative', flex: '1 1 220px' }}>
            <Search size={16} style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
            <input className="input" style={{ paddingLeft: 36 }} placeholder="Search products by name or SKU..." value={search} onChange={(e) => setSearch(e.target.value)} />
          </div>
          <div className="chip-group">
            {['All', 'Technology', 'Furniture', 'Office Supplies'].map((cat) => (
              <button key={cat} className={`chip ${category === cat ? 'active' : ''}`} onClick={() => setCategory(cat)}>{cat}</button>
            ))}
          </div>
        </div>
        <div className="product-grid">
          {filtered.slice(0, 48).map((p) => {
            const out = p.current_stock <= 0;
            return (
              <div key={p.id} className={`product-tile ${out ? 'disabled' : ''}`}>
                <div>
                  <div style={{ display: 'flex', justifyContent: 'space-between', gap: 6, alignItems: 'center' }}>
                    <span className="badge badge-muted">{p.sku}</span>
                    <span className={`badge ${p.status === 'ok' ? 'badge-ok' : p.status === 'low' ? 'badge-warn' : 'badge-danger'}`}>{p.current_stock} left</span>
                  </div>
                  <div style={{ marginTop: 10, fontWeight: 600, fontSize: 13.5, lineHeight: 1.35 }}>{p.name}</div>
                  <div style={{ fontSize: 11.5, color: 'var(--text-muted)', marginTop: 3 }}>{p.category} · Tax {((TAX_RATES[p.category] ?? 0.08) * 100).toFixed(0)}%</div>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 14, paddingTop: 10, borderTop: '1px solid var(--border)' }}>
                  <strong style={{ fontSize: 15 }}>{fmtMoney(p.selling_price)}</strong>
                  <button className="btn btn-soft btn-sm" disabled={out} onClick={() => addToCart(p)}><Plus size={14} /> Add</button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      <div className="card" style={{ position: 'sticky', top: 82 }}>
        <div className="card-header" style={{ marginBottom: 14 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}><ShoppingCart size={18} color="var(--primary)" /><h3 className="card-title">POS Checkout Cart</h3></div>
          <span className="badge badge-primary">{cart.reduce((s, c) => s + c.quantity, 0)} unit(s)</span>
        </div>
        <div style={{ display: 'grid', gap: 10, marginBottom: 14 }}>
          <div>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 4 }}>
              <label className="field-label" style={{ margin: 0 }}>Customer</label>
              <button type="button" className="btn btn-secondary btn-sm" style={{ padding: '2px 8px', fontSize: 11 }} onClick={() => setShowCustModal(true)}><UserPlus size={12} /> Quick Add</button>
            </div>
            <select className="select" value={customerId} onChange={(e) => { setCustomerId(e.target.value); const c = customers.find((x) => String(x.id) === e.target.value); if (c) setSegment(c.segment); }}>
              <option value="">Walk-in Customer</option>
              {customers.map((c) => <option key={c.id} value={c.id}>{c.name} ({c.segment})</option>)}
            </select>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8 }}>
            <div><label className="field-label">Region</label><select className="select" value={region} onChange={(e) => setRegion(e.target.value as any)}><option>West</option><option>East</option><option>Central</option><option>South</option></select></div>
            <div><label className="field-label">Payment Mode</label><select className="select" value={paymentMode} onChange={(e) => setPaymentMode(e.target.value as any)}><option value="upi">UPI</option><option value="card">Card</option><option value="cash">Cash</option><option value="bank_transfer">Bank Transfer</option></select></div>
          </div>
        </div>
        <div style={{ maxHeight: 270, overflowY: 'auto', display: 'grid', gap: 8, marginBottom: 14 }}>
          {cart.length === 0 ? (
            <div style={{ border: '1px dashed var(--border-strong)', borderRadius: 12, padding: 24, textAlign: 'center', color: 'var(--text-muted)', fontSize: 12.5 }}>
              Add products from the catalog.<div style={{ fontSize: 11, marginTop: 4 }}>Auto bulk discounts: <strong>10+ qty → 5%</strong> · <strong>20+ qty → 10%</strong></div>
            </div>
          ) : cart.map((row) => {
            const bPct = bulkRate(row.quantity) * 100;
            return (
              <div key={row.product.id} style={{ padding: 10, borderRadius: 11, background: 'var(--surface-alt)', border: '1px solid var(--border)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: 8 }}>
                  <div style={{ minWidth: 0 }}><div style={{ fontSize: 12.5, fontWeight: 600 }}>{row.product.name}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{fmtMoney(row.product.selling_price)} each {bPct > 0 && <span className="badge badge-ok" style={{ marginLeft: 6 }}>-{bPct}% bulk</span>}</div></div>
                  <button className="icon-btn" style={{ width: 26, height: 26 }} onClick={() => setQty(row.product.id, 0)}><Trash2 size={13} /></button>
                </div>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 8 }}>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 6 }}>
                    <button className="icon-btn" style={{ width: 26, height: 26 }} onClick={() => setQty(row.product.id, row.quantity - 1)}><Minus size={13} /></button>
                    <input type="number" min={1} max={row.product.current_stock} value={row.quantity} onChange={(e) => setQty(row.product.id, Math.max(1, Number(e.target.value) || 1))} className="input" style={{ width: 54, padding: '3px 6px', textAlign: 'center', fontSize: 12.5 }} />
                    <button className="icon-btn" style={{ width: 26, height: 26 }} onClick={() => setQty(row.product.id, row.quantity + 1)}><Plus size={13} /></button>
                  </div>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 5, fontSize: 11.5 }}>
                    <span style={{ color: 'var(--text-muted)' }}>Extra %:</span>
                    <input type="number" min={0} max={maxExtra} value={row.extraDiscount} onChange={(e) => setExtraDisc(row.product.id, Number(e.target.value))} className="input" style={{ width: 52, padding: '3px 6px', textAlign: 'right', fontSize: 12 }} />
                  </div>
                </div>
              </div>
            );
          })}
        </div>
        <div style={{ borderTop: '1px solid var(--border)', paddingTop: 12, display: 'grid', gap: 6, fontSize: 13 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-muted)' }}><span>Subtotal</span><span>{fmtMoney(summary.subtotal)}</span></div>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--ok)' }}><span>Discounts (Bulk + Extra)</span><span>- {fmtMoney(summary.discount)}</span></div>
          <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-muted)' }}><span>Category Tax</span><span>{fmtMoney(summary.tax)}</span></div>
          <div style={{ display: 'flex', justifyContent: 'space-between', fontSize: 16.5, fontWeight: 700, paddingTop: 8, borderTop: '1px solid var(--border)' }}><span>Total Payable</span><span>{fmtMoney(summary.total)}</span></div>
        </div>
        <button className="btn btn-primary" style={{ width: '100%', marginTop: 16, padding: '12px 16px' }} disabled={cart.length === 0 || submitting} onClick={handleCheckout}>
          <CreditCard size={16} />{submitting ? 'Completing Sale...' : 'Complete Sale & Generate Receipt'}
        </button>
      </div>

      {completedInvoice && <ReceiptModal invoice={completedInvoice} onClose={() => setCompletedInvoice(null)} />}
      {showCustModal && (
        <div className="overlay" onClick={() => setShowCustModal(false)}>
          <form className="modal" style={{ maxWidth: 400, padding: 22 }} onClick={(e) => e.stopPropagation()} onSubmit={handleAddCustomer}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}><h3 className="card-title">Quick-Add Customer</h3><button type="button" className="icon-btn" onClick={() => setShowCustModal(false)}><X size={15} /></button></div>
            <div style={{ display: 'grid', gap: 12 }}>
              <div><label className="field-label">Customer Name</label><input className="input" required value={newCustName} onChange={(e) => setNewCustName(e.target.value)} /></div>
              <div><label className="field-label">Segment</label><select className="select" value={newCustSeg} onChange={(e) => setNewCustSeg(e.target.value as any)}><option>Consumer</option><option>Corporate</option><option>Home Office</option></select></div>
              <button className="btn btn-primary" type="submit">Save Customer</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
