import React, { useEffect, useState } from 'react';
import { PackagePlus, RefreshCw, Search, Sliders, X } from 'lucide-react';
import { apiFetch, fmtMoney } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { ProductItem, StockMovement, Supplier } from '../types';

export const InventoryPage: React.FC = () => {
  const { user } = useAuth();
  const { notify } = useToast();
  const isAdmin = user?.role === 'admin';

  const [tab, setTab] = useState<'stock' | 'alerts' | 'movements'>('stock');
  const [summary, setSummary] = useState<any>(null);
  const [items, setItems] = useState<ProductItem[]>([]);
  const [alerts, setAlerts] = useState<ProductItem[]>([]);
  const [movements, setMovements] = useState<StockMovement[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');

  const [restockTarget, setRestockTarget] = useState<ProductItem | null>(null);
  const [restockQty, setRestockQty] = useState(20);
  const [adjustTarget, setAdjustTarget] = useState<ProductItem | null>(null);
  const [adjustDelta, setAdjustDelta] = useState(0);
  const [adjustNote, setAdjustNote] = useState('Cycle count reconciliation');

  const [showAdd, setShowAdd] = useState(false);
  const [newProd, setNewProd] = useState({ sku: '', name: '', category: 'Technology', sub_category: 'Accessories', cost_price: 45, selling_price: 79, current_stock: 25, supplier_id: 1 });

  const loadAll = async () => {
    const [sum, inv, al, mv, sup] = await Promise.all([
      apiFetch('/api/inventory/summary'),
      apiFetch<{ items: ProductItem[] }>(`/api/inventory?status_filter=${statusFilter}${search ? `&search=${encodeURIComponent(search)}` : ''}`),
      apiFetch<{ items: ProductItem[] }>('/api/inventory/alerts'),
      apiFetch<{ items: StockMovement[] }>('/api/inventory/movements?limit=80'),
      apiFetch<Supplier[]>('/api/suppliers'),
    ]);
    setSummary(sum); setItems(inv.items); setAlerts(al.items); setMovements(mv.items); setSuppliers(sup);
    if (sup.length > 0) setNewProd((p) => ({ ...p, supplier_id: p.supplier_id || sup[0].id }));
  };

  useEffect(() => { loadAll(); }, [statusFilter]);

  const handleRestock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!restockTarget) return;
    try {
      await apiFetch(`/api/inventory/${restockTarget.id}/restock`, { method: 'POST', body: JSON.stringify({ quantity: Number(restockQty), note: 'Replenishment order received' }) });
      notify(`Restocked +${restockQty} units of ${restockTarget.name}`, 'ok');
      setRestockTarget(null); loadAll();
    } catch (err: any) { notify(err.message, 'error'); }
  };

  const handleAdjust = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!adjustTarget) return;
    try {
      await apiFetch(`/api/inventory/${adjustTarget.id}/adjust`, { method: 'POST', body: JSON.stringify({ delta: Number(adjustDelta), note: adjustNote }) });
      notify(`Adjusted stock for ${adjustTarget.name}`, 'ok');
      setAdjustTarget(null); loadAll();
    } catch (err: any) { notify(err.message, 'error'); }
  };

  const handleCreateProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiFetch('/api/products', { method: 'POST', body: JSON.stringify({ ...newProd, cost_price: Number(newProd.cost_price), selling_price: Number(newProd.selling_price), current_stock: Number(newProd.current_stock), supplier_id: Number(newProd.supplier_id) }) });
      notify(`Created SKU ${newProd.sku.toUpperCase()}`, 'ok');
      setShowAdd(false); setNewProd({ sku: '', name: '', category: 'Technology', sub_category: 'Accessories', cost_price: 45, selling_price: 79, current_stock: 25, supplier_id: suppliers[0]?.id || 1 });
      loadAll();
    } catch (err: any) { notify(err.message, 'error'); }
  };

  return (
    <div className="page-enter" style={{ display: 'grid', gap: 18 }}>
      {summary && (
        <div className="kpi-grid">
          <div className="kpi-card"><div><div className="kpi-label">Active SKUs</div><div className="kpi-value">{summary.total_skus}</div><div className="kpi-meta">{summary.total_units.toLocaleString()} total units</div></div></div>
          <div className="kpi-card"><div><div className="kpi-label">Healthy Stock</div><div className="kpi-value" style={{ color: 'var(--ok)' }}>{summary.healthy_count}</div><div className="kpi-meta">Above reorder point</div></div></div>
          <div className="kpi-card clickable" onClick={() => setTab('alerts')}><div><div className="kpi-label">Low / Out of Stock</div><div className="kpi-value" style={{ color: 'var(--warn)' }}>{summary.low_stock_count + summary.out_of_stock_count}</div><div className="kpi-meta">{summary.out_of_stock_count} out · {summary.low_stock_count} low</div></div></div>
          {isAdmin && summary.stock_retail_value != null && (
            <div className="kpi-card"><div><div className="kpi-label">Retail Stock Value</div><div className="kpi-value">{fmtMoney(summary.stock_retail_value)}</div><div className="kpi-meta">Cost basis {fmtMoney(summary.stock_cost_value)}</div></div></div>
          )}
        </div>
      )}

      {/* Tabs + Controls */}
      <div className="card" style={{ padding: 14, display: 'flex', flexWrap: 'wrap', gap: 12, alignItems: 'center', justifyContent: 'space-between' }}>
        <div className="chip-group">
          <button className={`chip ${tab === 'stock' ? 'active' : ''}`} onClick={() => setTab('stock')}>Stock ({items.length})</button>
          <button className={`chip ${tab === 'alerts' ? 'active' : ''}`} onClick={() => setTab('alerts')}>Alerts ({alerts.length})</button>
          <button className={`chip ${tab === 'movements' ? 'active' : ''}`} onClick={() => setTab('movements')}>Movements Ledger</button>
        </div>

        <div style={{ display: 'flex', gap: 8, alignItems: 'center', flexWrap: 'wrap' }}>
          {tab === 'stock' && (
            <>
              <form onSubmit={(e) => { e.preventDefault(); loadAll(); }} style={{ position: 'relative' }}>
                <Search size={15} style={{ position: 'absolute', left: 10, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
                <input className="input" style={{ paddingLeft: 32, width: 220 }} placeholder="Search SKU or name..." value={search} onChange={(e) => setSearch(e.target.value)} />
              </form>
              <select className="select" style={{ width: 130 }} value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
                <option value="all">All Status</option><option value="ok">Healthy</option><option value="low">Low Stock</option><option value="out">Out of Stock</option>
              </select>
            </>
          )}
          {isAdmin && (
            <button className="btn btn-primary btn-sm" onClick={() => setShowAdd(true)}><PackagePlus size={14} /> Add Product</button>
          )}
        </div>
      </div>

      {/* TAB 1: STOCK TABLE */}
      {tab === 'stock' && (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Product & SKU</th><th>Price</th><th>Stock vs ROP</th><th>Cover Days</th><th>Status</th>{isAdmin && <th className="text-right">Actions</th>}</tr></thead>
              <tbody>
                {items.map((p) => {
                  const pct = Math.min(100, Math.round((p.current_stock / Math.max(1, p.reorder_level * 2)) * 100));
                  const fill = p.status === 'ok' ? 'var(--ok)' : p.status === 'low' ? 'var(--warn)' : 'var(--danger)';
                  return (
                    <tr key={p.id}>
                      <td><div style={{ fontWeight: 600 }}>{p.name}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{p.sku} · {p.category} · {p.supplier_name} ({p.lead_time_days}d)</div></td>
                      <td><strong>{fmtMoney(p.selling_price)}</strong>{isAdmin && p.cost_price != null && <div style={{ fontSize: 11, color: 'var(--text-muted)' }}>Cost {fmtMoney(p.cost_price)} ({p.margin_percent}%)</div>}</td>
                      <td>
                        <div style={{ fontSize: 12 }}><strong>{p.current_stock}</strong> <span style={{ color: 'var(--text-muted)' }}>/ ROP {p.reorder_level}</span></div>
                        <div className="stock-bar-bg"><div className="stock-bar-fill" style={{ width: `${pct}%`, background: fill }} /></div>
                      </td>
                      <td style={{ fontSize: 12.5 }}>{p.days_of_cover != null ? `${p.days_of_cover}d` : '—'}</td>
                      <td><span className={`badge ${p.status === 'ok' ? 'badge-ok' : p.status === 'low' ? 'badge-warn' : 'badge-danger'}`}>{p.status.toUpperCase()}</span></td>
                      {isAdmin && (
                        <td className="text-right">
                          <div style={{ display: 'inline-flex', gap: 6 }}>
                            <button className="btn btn-soft btn-sm" onClick={() => { setRestockTarget(p); setRestockQty(Math.max(15, p.suggested_order_qty || 20)); }}><RefreshCw size={13} /> Restock</button>
                            <button className="btn btn-secondary btn-sm" onClick={() => { setAdjustTarget(p); setAdjustDelta(0); }}><Sliders size={13} /></button>
                          </div>
                        </td>
                      )}
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: ALERTS */}
      {tab === 'alerts' && (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Product</th><th>Supplier (Lead Time)</th><th className="text-right">Current Stock</th><th className="text-right">ROP</th><th className="text-right">Suggested Order</th>{isAdmin && <th className="text-right">Quick Restock</th>}</tr></thead>
              <tbody>
                {alerts.length === 0 ? (
                  <tr><td colSpan={6} style={{ textAlign: 'center', padding: 28, color: 'var(--ok)' }}>No low-stock or out-of-stock alerts!</td></tr>
                ) : alerts.map((a) => (
                  <tr key={a.id}>
                    <td><div style={{ fontWeight: 600 }}>{a.name}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{a.sku}</div></td>
                    <td>{a.supplier_name} ({a.lead_time_days}d)</td>
                    <td className="text-right"><span className={`badge ${a.status === 'out' ? 'badge-danger' : 'badge-warn'}`}>{a.current_stock}</span></td>
                    <td className="text-right">{a.reorder_level}</td>
                    <td className="text-right" style={{ fontWeight: 700, color: 'var(--primary)' }}>+{a.suggested_order_qty} units</td>
                    {isAdmin && (
                      <td className="text-right">
                        <button className="btn btn-primary btn-sm" onClick={() => { setRestockTarget(a); setRestockQty(Math.max(10, a.suggested_order_qty)); }}>Order & Restock</button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 3: MOVEMENTS LEDGER */}
      {tab === 'movements' && (
        <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Timestamp</th><th>Product</th><th>Reason</th><th className="text-right">Change</th><th className="text-right">Balance After</th><th>Note</th></tr></thead>
              <tbody>
                {movements.map((m) => (
                  <tr key={m.id}>
                    <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>{new Date(m.created_at).toLocaleString()}</td>
                    <td><div style={{ fontWeight: 600 }}>{m.product_name}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{m.sku}</div></td>
                    <td><span className={`badge ${m.reason === 'sale' ? 'badge-warn' : m.reason === 'restock' ? 'badge-ok' : 'badge-muted'}`}>{m.reason}</span></td>
                    <td className="text-right" style={{ fontWeight: 700, color: m.change_qty >= 0 ? 'var(--ok)' : 'var(--danger)' }}>{m.change_qty > 0 ? `+${m.change_qty}` : m.change_qty}</td>
                    <td className="text-right" style={{ fontWeight: 600 }}>{m.balance_after}</td>
                    <td style={{ fontSize: 12, color: 'var(--text-muted)' }}>{m.note || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Restock Modal */}
      {restockTarget && (
        <div className="overlay" onClick={() => setRestockTarget(null)}>
          <form className="modal" style={{ maxWidth: 420, padding: 22 }} onClick={(e) => e.stopPropagation()} onSubmit={handleRestock}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}><h3 className="card-title">Restock {restockTarget.sku}</h3><button type="button" className="icon-btn" onClick={() => setRestockTarget(null)}><X size={15} /></button></div>
            <p className="card-desc" style={{ marginBottom: 14 }}>{restockTarget.name} · Current stock: {restockTarget.current_stock}</p>
            <label className="field-label">Units to Add</label>
            <input className="input" type="number" min={1} required value={restockQty} onChange={(e) => setRestockQty(Number(e.target.value))} />
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 18 }}>
              <button type="button" className="btn btn-secondary" onClick={() => setRestockTarget(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary">Confirm Restock</button>
            </div>
          </form>
        </div>
      )}

      {/* Adjust Modal */}
      {adjustTarget && (
        <div className="overlay" onClick={() => setAdjustTarget(null)}>
          <form className="modal" style={{ maxWidth: 420, padding: 22 }} onClick={(e) => e.stopPropagation()} onSubmit={handleAdjust}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 12 }}><h3 className="card-title">Manual Stock Adjustment</h3><button type="button" className="icon-btn" onClick={() => setAdjustTarget(null)}><X size={15} /></button></div>
            <p className="card-desc" style={{ marginBottom: 14 }}>{adjustTarget.name} · Current: {adjustTarget.current_stock}</p>
            <div style={{ display: 'grid', gap: 10 }}>
              <div><label className="field-label">Delta (+ or -)</label><input className="input" type="number" required value={adjustDelta} onChange={(e) => setAdjustDelta(Number(e.target.value))} /></div>
              <div><label className="field-label">Reason Note</label><input className="input" required value={adjustNote} onChange={(e) => setAdjustNote(e.target.value)} /></div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 18 }}>
              <button type="button" className="btn btn-secondary" onClick={() => setAdjustTarget(null)}>Cancel</button>
              <button type="submit" className="btn btn-primary">Apply Adjustment</button>
            </div>
          </form>
        </div>
      )}

      {/* Add Product Modal */}
      {showAdd && (
        <div className="overlay" onClick={() => setShowAdd(false)}>
          <form className="modal" style={{ padding: 22 }} onClick={(e) => e.stopPropagation()} onSubmit={handleCreateProduct}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}><h3 className="card-title">Add New Product</h3><button type="button" className="icon-btn" onClick={() => setShowAdd(false)}><X size={15} /></button></div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
              <div><label className="field-label">SKU</label><input className="input" required placeholder="TEC-AC-9001" value={newProd.sku} onChange={(e) => setNewProd({ ...newProd, sku: e.target.value })} /></div>
              <div><label className="field-label">Supplier</label><select className="select" value={newProd.supplier_id} onChange={(e) => setNewProd({ ...newProd, supplier_id: Number(e.target.value) })}>{suppliers.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.lead_time_days}d)</option>)}</select></div>
              <div style={{ gridColumn: '1 / -1' }}><label className="field-label">Product Name</label><input className="input" required value={newProd.name} onChange={(e) => setNewProd({ ...newProd, name: e.target.value })} /></div>
              <div><label className="field-label">Category</label><select className="select" value={newProd.category} onChange={(e) => setNewProd({ ...newProd, category: e.target.value })}><option>Technology</option><option>Furniture</option><option>Office Supplies</option></select></div>
              <div><label className="field-label">Sub-Category</label><input className="input" required value={newProd.sub_category} onChange={(e) => setNewProd({ ...newProd, sub_category: e.target.value })} /></div>
              <div><label className="field-label">Cost Price ($)</label><input className="input" type="number" step="0.01" min={0.5} required value={newProd.cost_price} onChange={(e) => setNewProd({ ...newProd, cost_price: Number(e.target.value) })} /></div>
              <div><label className="field-label">Selling Price ($)</label><input className="input" type="number" step="0.01" min={1} required value={newProd.selling_price} onChange={(e) => setNewProd({ ...newProd, selling_price: Number(e.target.value) })} /></div>
              <div style={{ gridColumn: '1 / -1' }}><label className="field-label">Opening Stock</label><input className="input" type="number" min={0} required value={newProd.current_stock} onChange={(e) => setNewProd({ ...newProd, current_stock: Number(e.target.value) })} /></div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 18 }}>
              <button type="button" className="btn btn-secondary" onClick={() => setShowAdd(false)}>Cancel</button>
              <button type="submit" className="btn btn-primary">Create Product</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
