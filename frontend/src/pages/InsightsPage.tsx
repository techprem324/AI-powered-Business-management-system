import React, { useEffect, useState } from 'react';
import { Award, BrainCircuit, RefreshCw, Sparkles } from 'lucide-react';
import {
  Area, AreaChart, Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer,
  Scatter, ScatterChart, Tooltip, XAxis, YAxis,
} from 'recharts';
import { apiFetch, fmtMoney } from '../api/client';
import { useToast } from '../context/ToastContext';
import { ProductItem } from '../types';

export const InsightsPage: React.FC = () => {
  const { notify } = useToast();
  const [overview, setOverview] = useState<any>(null);
  const [forecast, setForecast] = useState<any>(null);
  const [logs, setLogs] = useState<any[]>([]);
  const [products, setProducts] = useState<ProductItem[]>([]);
  const [retraining, setRetraining] = useState(false);

  // What-If state
  const [category, setCategory] = useState('Technology');
  const [subCategory, setSubCategory] = useState('Phones');
  const [unitPrice, setUnitPrice] = useState(499);
  const [quantity, setQuantity] = useState(4);
  const [discountPct, setDiscountPct] = useState(10);
  const [simResult, setSimResult] = useState<any>(null);
  const [simBusy, setSimBusy] = useState(false);

  const loadAll = async () => {
    const [ov, fc, lg, pr] = await Promise.all([
      apiFetch('/api/ml/overview'),
      apiFetch('/api/ml/forecast'),
      apiFetch<{ items: any[] }>('/api/ml/predictions-log'),
      apiFetch<{ items: ProductItem[] }>('/api/products?page_size=60'),
    ]);
    setOverview(ov); setForecast(fc); setLogs(lg.items); setProducts(pr.items);
  };

  useEffect(() => { loadAll(); }, []);

  const runWhatIf = async () => {
    setSimBusy(true);
    try {
      const res = await apiFetch('/api/ml/predict-profit', {
        method: 'POST',
        body: JSON.stringify({ category, sub_category: subCategory, unit_price: Number(unitPrice), quantity: Number(quantity), discount_percent: Number(discountPct), region: 'West', segment: 'Consumer', order_month: new Date().getMonth() + 1 }),
      });
      setSimResult(res);
      apiFetch<{ items: any[] }>('/api/ml/predictions-log').then((r) => setLogs(r.items));
    } catch (err: any) { notify(err.message, 'error'); }
    finally { setSimBusy(false); }
  };

  const handleRetrain = async () => {
    setRetraining(true);
    try {
      const res = await apiFetch('/api/ml/retrain', { method: 'POST' });
      notify(`Models retrained! Active best model: ${res.best_model}`, 'ok');
      loadAll();
    } catch (err: any) { notify(err.message, 'error'); }
    finally { setRetraining(false); }
  };

  if (!overview || !forecast) return <div className="skeleton" style={{ height: 320 }} />;
  const { profit } = overview;

  return (
    <div className="page-enter" style={{ display: 'grid', gap: 20 }}>
      {/* Header banner */}
      <div className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', flexWrap: 'wrap', gap: 12 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div className="kpi-icon" style={{ background: 'var(--primary-soft)', color: 'var(--primary)' }}><BrainCircuit size={20} /></div>
          <div>
            <div style={{ fontWeight: 700, fontSize: 15 }}>Active Model: {profit.best_model}</div>
            <div style={{ fontSize: 12, color: 'var(--text-muted)' }}>
              Trained on {profit.dataset_rows.toLocaleString()} historical retail lines · Time-split test year: {profit.time_split.test_year}
            </div>
          </div>
        </div>
        <button className="btn btn-secondary btn-sm" disabled={retraining} onClick={handleRetrain}>
          <RefreshCw size={14} /> {retraining ? 'Retraining...' : 'Retrain Models from CSV'}
        </button>
      </div>

      {/* Model Comparison Table + Feature Importance */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header">
            <div><h3 className="card-title">3-Model Profit Benchmark (Time-Based Split)</h3><p className="card-desc">Train ≤ 2017 ({profit.time_split.train_rows}) · Test 2018 ({profit.time_split.test_rows})</p></div>
            <span className="badge badge-primary"><Award size={12} /> {profit.best_model}</span>
          </div>
          <div className="table-wrap">
            <table className="data-table">
              <thead><tr><th>Algorithm</th><th className="text-right">RMSE ($)</th><th className="text-right">MAE ($)</th><th className="text-right">R²</th></tr></thead>
              <tbody>
                {profit.time_split.models.map((r: any) => (
                  <tr key={r.model} style={{ fontWeight: r.model === profit.best_model ? 700 : 400 }}>
                    <td>{r.model} {r.model === profit.best_model && <span className="badge badge-ok" style={{ marginLeft: 6 }}>Active</span>}</td>
                    <td className="text-right">{r.rmse.toFixed(2)}</td>
                    <td className="text-right">{r.mae.toFixed(2)}</td>
                    <td className="text-right" style={{ color: 'var(--primary)' }}>{r.r2.toFixed(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="card">
          <div className="card-header"><div><h3 className="card-title">Random Forest Feature Importance</h3><p className="card-desc">Explainability breakdown aggregated per original feature</p></div></div>
          <div style={{ width: '100%', height: 230 }}>
            <ResponsiveContainer>
              <BarChart data={profit.feature_importances} layout="vertical" margin={{ left: 24, right: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" horizontal={false} />
                <XAxis type="number" unit="%" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                <YAxis type="category" dataKey="feature" width={92} tick={{ fontSize: 11.5, fill: 'var(--text)' }} />
                <Tooltip formatter={(v: any) => `${v}%`} />
                <Bar dataKey="importance" name="Importance" fill="#4f46e5" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* Monthly Forecast vs Naive + Predicted vs Actual Scatter */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header"><div><h3 className="card-title">Next-Month Profit Forecast vs Naive Baseline</h3><p className="card-desc">{forecast.honest_note}</p></div></div>
          <div style={{ width: '100%', height: 250 }}>
            <ResponsiveContainer>
              <AreaChart data={forecast.monthly_series}>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" vertical={false} />
                <XAxis dataKey="period" tick={{ fontSize: 10.5, fill: 'var(--text-muted)' }} />
                <YAxis tick={{ fontSize: 11, fill: 'var(--text-muted)' }} tickFormatter={(v) => `$${(v / 1000).toFixed(0)}k`} />
                <Tooltip formatter={(v: any) => (v != null ? fmtMoney(Number(v)) : '—')} />
                <Legend />
                <Area type="monotone" dataKey="actual_profit" name="Historical" stroke="#4f46e5" fill="rgba(79,70,229,0.14)" strokeWidth={2.2} />
                <Area type="monotone" dataKey="forecast_profit" name="ML Forecast" stroke="#10b981" fill="none" strokeDasharray="5 4" strokeWidth={2.4} />
                <Area type="monotone" dataKey="naive_baseline" name="Naive Baseline" stroke="#f59e0b" fill="none" strokeDasharray="3 3" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card">
          <div className="card-header"><div><h3 className="card-title">Predicted vs Actual Profit (Held-Out Test)</h3><p className="card-desc">Sampled test lines from {profit.best_model}</p></div></div>
          <div style={{ width: '100%', height: 250 }}>
            <ResponsiveContainer>
              <ScatterChart>
                <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                <XAxis type="number" dataKey="actual" name="Actual" unit="$" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                <YAxis type="number" dataKey="predicted" name="Predicted" unit="$" tick={{ fontSize: 11, fill: 'var(--text-muted)' }} />
                <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                <Scatter name="Test Orders" data={profit.predicted_vs_actual} fill="#0d9488" fillOpacity={0.65} />
              </ScatterChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      {/* What-If Profit Predictor */}
      <div className="grid-2">
        <div className="card">
          <div className="card-header"><div><h3 className="card-title">What-If Profit Predictor</h3><p className="card-desc">Simulate discount erosion before offering promotions</p></div></div>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
            <div style={{ gridColumn: '1 / -1' }}>
              <label className="field-label">Pick Catalog Product (Optional)</label>
              <select className="select" onChange={(e) => { const p = products.find((x) => String(x.id) === e.target.value); if (p) { setCategory(p.category); setSubCategory(p.sub_category); setUnitPrice(p.selling_price); } }}>
                <option value="">— Custom Parameters —</option>
                {products.map((p) => <option key={p.id} value={p.id}>{p.name} ({fmtMoney(p.selling_price)})</option>)}
              </select>
            </div>
            <div><label className="field-label">Category</label><select className="select" value={category} onChange={(e) => setCategory(e.target.value)}><option>Technology</option><option>Furniture</option><option>Office Supplies</option></select></div>
            <div><label className="field-label">Unit Price ($)</label><input className="input" type="number" min={1} value={unitPrice} onChange={(e) => setUnitPrice(Number(e.target.value))} /></div>
            <div><label className="field-label">Quantity: {quantity}</label><input type="range" min={1} max={30} value={quantity} onChange={(e) => setQuantity(Number(e.target.value))} style={{ width: '100%' }} /></div>
            <div><label className="field-label">Discount: {discountPct}%</label><input type="range" min={0} max={50} step={5} value={discountPct} onChange={(e) => setDiscountPct(Number(e.target.value))} style={{ width: '100%' }} /></div>
          </div>
          <button className="btn btn-primary" style={{ marginTop: 14 }} disabled={simBusy} onClick={runWhatIf}><Sparkles size={15} /> {simBusy ? 'Predicting...' : 'Predict Profit'}</button>
        </div>

        <div className="card" style={{ display: 'flex', flexDirection: 'column', justifyContent: 'center' }}>
          {simResult ? (
            <div style={{ display: 'grid', gap: 12 }}>
              <div style={{ padding: 18, borderRadius: 14, background: simResult.predicted_profit >= 0 ? 'var(--ok-soft)' : 'var(--danger-soft)' }}>
                <div style={{ fontSize: 12, fontWeight: 600, color: 'var(--text-muted)' }}>Predicted Net Profit ({simResult.model_name})</div>
                <div style={{ fontSize: 30, fontWeight: 700, color: simResult.predicted_profit >= 0 ? 'var(--ok)' : 'var(--danger)', marginTop: 4 }}>{fmtMoney(simResult.predicted_profit)}</div>
                <div style={{ fontSize: 12.5, marginTop: 4 }}>Net Sales: <strong>{fmtMoney(simResult.net_sales)}</strong> · Projected Margin: <strong>{simResult.predicted_margin_percent}%</strong></div>
              </div>
              <div style={{ fontSize: 13, color: 'var(--text-muted)' }}>{simResult.advisory}</div>
            </div>
          ) : (
            <div style={{ textAlign: 'center', color: 'var(--text-muted)', fontSize: 13 }}>Adjust quantity or discount and click <strong>Predict Profit</strong> to test profitability live.</div>
          )}
        </div>
      </div>

      {/* Predictions Log */}
      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <div style={{ padding: '16px 20px', borderBottom: '1px solid var(--border)' }}><h3 className="card-title">Predictions Log (Predicted vs Realised Profit)</h3><p className="card-desc">Every live POS sale line is automatically scored and logged here</p></div>
        <div className="table-wrap">
          <table className="data-table">
            <thead><tr><th>Kind</th><th>Product</th><th>Model</th><th className="text-right">Predicted</th><th className="text-right">Realised</th><th className="text-right">Error</th></tr></thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id}>
                  <td><span className={`badge ${l.kind === 'sale_line' ? 'badge-primary' : 'badge-muted'}`}>{l.kind}</span></td>
                  <td><div style={{ fontWeight: 600 }}>{l.product_name}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{l.period}</div></td>
                  <td>{l.model_name}</td>
                  <td className="text-right" style={{ fontWeight: 600 }}>{fmtMoney(l.predicted_value)}</td>
                  <td className="text-right">{l.actual_value != null ? fmtMoney(l.actual_value) : '—'}</td>
                  <td className="text-right" style={{ color: 'var(--text-muted)' }}>{l.error != null ? fmtMoney(l.error) : '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
