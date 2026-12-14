import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertTriangle, BrainCircuit, DollarSign, ReceiptText, ShoppingBag, TrendingUp } from 'lucide-react';
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Cell, Legend, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { apiFetch, fmtCompactMoney, fmtMoney } from '../api/client';
import { useAuth } from '../context/AuthContext';

const RANGES = [{ key: '7d', label: '7D' }, { key: '30d', label: '30D' }, { key: '90d', label: '90D' }, { key: '365d', label: '1Y' }, { key: 'all', label: 'All' }];
const PIE_COLORS = ['#4f46e5', '#0d9488', '#f59e0b', '#ec4899'];

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [range, setRange] = useState('30d');
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    setLoading(true); setError('');
    const ep = user?.role === 'admin' ? `/api/dashboard/summary?range=${range}` : '/api/dashboard/me';
    apiFetch(ep).then(setData).catch((e) => setError(e.message)).finally(() => setLoading(false));
  }, [range, user?.role]);

  if (loading) return <div className="kpi-grid">{[1, 2, 3, 4].map((i) => <div key={i} className="skeleton" style={{ height: 112 }} />)}</div>;
  if (error || !data) return <div className="card" style={{ color: 'var(--danger)' }}>{error || 'Failed to load dashboard.'}</div>;

  if (user?.role !== 'admin') {
    return (
      <div className="page-enter" style={{ display: 'grid', gap: 20 }}>
        <div className="kpi-grid">
          <div className="kpi-card"><div><div className="kpi-label">My Sales Today</div><div className="kpi-value">{fmtMoney(data.today_sales)}</div><div className="kpi-meta">{data.today_orders} invoice(s) today</div></div><div className="kpi-icon" style={{ background: 'var(--primary-soft)', color: 'var(--primary)' }}><DollarSign size={20} /></div></div>
          <div className="kpi-card"><div><div className="kpi-label">Total Invoices Processed</div><div className="kpi-value">{data.total_my_orders}</div><div className="kpi-meta">Assigned to {data.cashier_name}</div></div><div className="kpi-icon" style={{ background: 'var(--teal-soft)', color: 'var(--teal)' }}><ReceiptText size={20} /></div></div>
          <div className="kpi-card clickable" onClick={() => navigate('/inventory')}><div><div className="kpi-label">Low-Stock Alerts</div><div className="kpi-value">{data.low_stock_count} SKUs</div><div className="kpi-meta">Check stock availability</div></div><div className="kpi-icon" style={{ background: 'var(--warn-soft)', color: 'var(--warn)' }}><AlertTriangle size={20} /></div></div>
        </div>
        <div className="card">
          <div className="card-header"><div><h3 className="card-title">My Recent Invoices</h3><p className="card-desc">Only transactions created under your cashier account</p></div><button className="btn btn-primary btn-sm" onClick={() => navigate('/billing')}>Open POS Billing</button></div>
          <div className="table-wrap"><table className="data-table"><thead><tr><th>Invoice #</th><th>Customer</th><th>Payment</th><th>Items</th><th className="text-right">Total</th></tr></thead><tbody>
            {data.recent_invoices.map((inv: any) => (<tr key={inv.id}><td style={{ fontWeight: 600 }}>{inv.invoice_number}</td><td>{inv.customer_name}</td><td style={{ textTransform: 'uppercase' }}>{inv.payment_mode}</td><td>{inv.items.length}</td><td className="text-right" style={{ fontWeight: 600 }}>{fmtMoney(inv.total)}</td></tr>))}
          </tbody></table></div>
        </div>
      </div>
    );
  }

  const { kpis, forecast_card } = data;
  const deltaEl = (v: number) => <span className={v >= 0 ? 'delta-up' : 'delta-down'}>{v >= 0 ? `+${v}%` : `${v}%`}</span>;

  return (
    <div className="page-enter" style={{ display: 'grid', gap: 20 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div className="chip-group">{RANGES.map((r) => <button key={r.key} className={`chip ${range === r.key ? 'active' : ''}`} onClick={() => setRange(r.key)}>{r.label}</button>)}</div>
        <button className="btn btn-primary btn-sm" onClick={() => navigate('/billing')}><ReceiptText size={15} />New POS Sale</button>
      </div>
      <div className="kpi-grid">
        <div className="kpi-card"><div><div className="kpi-label">Revenue ({range})</div><div className="kpi-value">{fmtCompactMoney(kpis.revenue)}</div><div className="kpi-meta">{range !== 'all' ? <>{deltaEl(kpis.revenue_delta)} vs prior</> : 'All history'}</div></div><div className="kpi-icon" style={{ background: 'var(--primary-soft)', color: 'var(--primary)' }}><DollarSign size={19} /></div></div>
        <div className="kpi-card"><div><div className="kpi-label">Net Profit</div><div className="kpi-value">{fmtCompactMoney(kpis.profit)}</div><div className="kpi-meta">{kpis.margin_percent}% margin {range !== 'all' && <>· {deltaEl(kpis.profit_delta)}</>}</div></div><div className="kpi-icon" style={{ background: 'var(--ok-soft)', color: 'var(--ok)' }}><TrendingUp size={19} /></div></div>
        <div className="kpi-card"><div><div className="kpi-label">Today's Sales</div><div className="kpi-value">{fmtMoney(kpis.today_sales)}</div><div className="kpi-meta">{kpis.today_orders} order(s) today</div></div><div className="kpi-icon" style={{ background: 'var(--teal-soft)', color: 'var(--teal)' }}><ShoppingBag size={19} /></div></div>
        <div className="kpi-card"><div><div className="kpi-label">Orders & AOV</div><div className="kpi-value">{kpis.orders}</div><div className="kpi-meta">Avg {fmtMoney(kpis.avg_order_value)}</div></div><div className="kpi-icon" style={{ background: 'var(--primary-soft)', color: 'var(--primary)' }}><ReceiptText size={19} /></div></div>
        <div className="kpi-card clickable" onClick={() => navigate('/inventory')}><div><div className="kpi-label">Low / Out Stock</div><div className="kpi-value">{kpis.low_stock_count} SKUs</div><div className="kpi-meta">{kpis.out_of_stock_count} out · {kpis.total_skus} total</div></div><div className="kpi-icon" style={{ background: 'var(--warn-soft)', color: 'var(--warn)' }}><AlertTriangle size={19} /></div></div>
        <div className="kpi-card clickable" onClick={() => navigate('/insights')}><div><div className="kpi-label">AI Forecast ({forecast_card.next_period})</div><div className="kpi-value">{fmtCompactMoney(forecast_card.predicted_profit)}</div><div className="kpi-meta">{forecast_card.best_model}</div></div><div className="kpi-icon" style={{ background: 'var(--teal-soft)', color: 'var(--teal)' }}><BrainCircuit size={19} /></div></div>
      </div>

      <div className="grid-3">
        <div className="card">
          <div className="card-header"><div><h3 className="card-title">Revenue & Profit Trend</h3><p className="card-desc">Live aggregation from completed POS invoices</p></div></div>
          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer><AreaChart data={data.trend}>
              <defs><linearGradient id="revG" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#4f46e5" stopOpacity={0.24} /><stop offset="95%" stopColor="#4f46e5" stopOpacity={0} /></linearGradient><linearGradient id="profG" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#10b981" stopOpacity={0.24} /><stop offset="95%" stopColor="#10b981" stopOpacity={0} /></linearGradient></defs>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} /><XAxis dataKey="period" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} /><YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} tickFormatter={(v) => `$${v}`} /><Tooltip formatter={(v: any) => fmtMoney(Number(v))} /><Legend />
              <Area type="monotone" dataKey="revenue" name="Revenue" stroke="#4f46e5" strokeWidth={2.2} fill="url(#revG)" />
              <Area type="monotone" dataKey="profit" name="Profit" stroke="#10b981" strokeWidth={2.2} fill="url(#profG)" />
            </AreaChart></ResponsiveContainer>
          </div>
        </div>
        <div className="card">
          <div className="card-header"><div><h3 className="card-title">Category Revenue Split</h3><p className="card-desc">Share of net sales by category</p></div></div>
          <div style={{ width: '100%', height: 280 }}>
            <ResponsiveContainer><PieChart><Pie data={data.category_breakdown} dataKey="revenue" nameKey="category" innerRadius={58} outerRadius={92} paddingAngle={4}>{data.category_breakdown.map((_: any, i: number) => <Cell key={i} fill={PIE_COLORS[i % PIE_COLORS.length]} />)}</Pie><Tooltip formatter={(v: any) => fmtMoney(Number(v))} /><Legend /></PieChart></ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header"><div><h3 className="card-title">Regional Performance</h3><p className="card-desc">Revenue vs profit across sales regions</p></div></div>
          <div style={{ width: '100%', height: 240 }}>
            <ResponsiveContainer><BarChart data={data.region_breakdown}><CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} /><XAxis dataKey="region" tick={{ fontSize: 11.5, fill: 'var(--text-muted)' }} /><YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} /><Tooltip formatter={(v: any) => fmtMoney(Number(v))} /><Legend /><Bar dataKey="revenue" name="Revenue" fill="#4f46e5" radius={[6, 6, 0, 0]} /><Bar dataKey="profit" name="Profit" fill="#0d9488" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer>
          </div>
        </div>
        <div className="card">
          <div className="card-header"><div><h3 className="card-title">Top Performing Products</h3><p className="card-desc">Highest revenue SKUs in selected range</p></div></div>
          <div className="table-wrap"><table className="data-table"><thead><tr><th>Product</th><th className="text-right">Units</th><th className="text-right">Revenue</th><th className="text-right">Profit</th></tr></thead><tbody>
            {data.top_products.map((tp: any) => (<tr key={tp.product_id}><td><div style={{ fontWeight: 600 }}>{tp.name}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{tp.category}</div></td><td className="text-right">{tp.units}</td><td className="text-right" style={{ fontWeight: 600 }}>{fmtMoney(tp.revenue)}</td><td className="text-right" style={{ color: tp.profit >= 0 ? 'var(--ok)' : 'var(--danger)', fontWeight: 600 }}>{fmtMoney(tp.profit)}</td></tr>))}
          </tbody></table></div>
        </div>
      </div>

      <div className="grid-2">
        <div className="card">
          <div className="card-header"><div><h3 className="card-title">Low-Stock & Reorder Watchlist</h3><p className="card-desc">Products at or below statistical ROP</p></div><button className="btn btn-secondary btn-sm" onClick={() => navigate('/inventory')}>View Alerts</button></div>
          <div className="table-wrap"><table className="data-table"><thead><tr><th>SKU / Product</th><th className="text-right">Stock / ROP</th><th className="text-right">Status</th></tr></thead><tbody>
            {data.low_stock_alerts.map((item: any) => (<tr key={item.id}><td><div style={{ fontWeight: 600 }}>{item.name}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{item.sku} · Order {item.suggested_order_qty}u</div></td><td className="text-right"><strong>{item.current_stock}</strong> / {item.reorder_level}</td><td className="text-right"><span className={`badge ${item.status === 'out' ? 'badge-danger' : 'badge-warn'}`}>{item.status === 'out' ? 'Out' : 'Low'}</span></td></tr>))}
          </tbody></table></div>
        </div>
        <div className="card">
          <div className="card-header"><div><h3 className="card-title">Recent POS Invoices</h3><p className="card-desc">Latest sales across all counters</p></div><button className="btn btn-secondary btn-sm" onClick={() => navigate('/invoices')}>All Invoices</button></div>
          <div className="table-wrap"><table className="data-table"><thead><tr><th>Invoice</th><th>Customer</th><th className="text-right">Total</th><th className="text-right">Profit</th></tr></thead><tbody>
            {data.recent_invoices.map((inv: any) => (<tr key={inv.id}><td><div style={{ fontWeight: 600 }}>{inv.invoice_number}</div><div style={{ fontSize: 11, color: 'var(--text-muted)', textTransform: 'uppercase' }}>{inv.payment_mode}</div></td><td>{inv.customer_name}</td><td className="text-right" style={{ fontWeight: 600 }}>{fmtMoney(inv.total)}</td><td className="text-right" style={{ color: (inv.profit ?? 0) >= 0 ? 'var(--ok)' : 'var(--danger)', fontWeight: 600 }}>{fmtMoney(inv.profit ?? 0)}</td></tr>))}
          </tbody></table></div>
        </div>
      </div>
    </div>
  );
};
