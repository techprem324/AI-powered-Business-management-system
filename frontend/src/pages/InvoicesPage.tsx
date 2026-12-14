import React, { useEffect, useState } from 'react';
import { Download, Eye, Search, X } from 'lucide-react';
import { apiFetch, downloadPdf, fmtMoney } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { Invoice } from '../types';

export const InvoicesPage: React.FC = () => {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';
  const [invoices, setInvoices] = useState<Invoice[]>([]);
  const [search, setSearch] = useState('');
  const [loading, setLoading] = useState(true);
  const [selected, setSelected] = useState<Invoice | null>(null);

  const load = (q = search) => {
    setLoading(true);
    apiFetch<{ items: Invoice[] }>(`/api/invoices?page_size=50${q ? `&search=${encodeURIComponent(q)}` : ''}`)
      .then((r) => setInvoices(r.items))
      .finally(() => setLoading(false));
  };

  useEffect(() => { load(''); }, []);

  return (
    <div className="page-enter" style={{ display: 'grid', gap: 18 }}>
      <div className="card" style={{ padding: 14, display: 'flex', gap: 12, alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap' }}>
        <form onSubmit={(e) => { e.preventDefault(); load(search); }} style={{ position: 'relative', flex: '1 1 260px', maxWidth: 420 }}>
          <Search size={16} style={{ position: 'absolute', left: 12, top: '50%', transform: 'translateY(-50%)', color: 'var(--text-muted)' }} />
          <input className="input" style={{ paddingLeft: 36 }} placeholder="Search by invoice number..." value={search} onChange={(e) => setSearch(e.target.value)} />
        </form>
        <span className="badge badge-muted">{invoices.length} invoices loaded</span>
      </div>

      <div className="card" style={{ padding: 0, overflow: 'hidden' }}>
        <div className="table-wrap">
          <table className="data-table">
            <thead>
              <tr>
                <th>Invoice #</th>
                <th>Date</th>
                <th>Customer</th>
                <th>Cashier</th>
                <th>Payment</th>
                <th className="text-right">Total</th>
                {isAdmin && <th className="text-right">Profit</th>}
                <th className="text-right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={isAdmin ? 8 : 7} style={{ textAlign: 'center', padding: 28, color: 'var(--text-muted)' }}>Loading invoices...</td></tr>
              ) : invoices.length === 0 ? (
                <tr><td colSpan={isAdmin ? 8 : 7} style={{ textAlign: 'center', padding: 28, color: 'var(--text-muted)' }}>No invoices found.</td></tr>
              ) : invoices.map((inv) => (
                <tr key={inv.id}>
                  <td style={{ fontWeight: 600 }}>{inv.invoice_number}</td>
                  <td style={{ color: 'var(--text-muted)', fontSize: 12 }}>{new Date(inv.created_at).toLocaleString()}</td>
                  <td>{inv.customer_name}</td>
                  <td>{inv.cashier_name}</td>
                  <td><span className="badge badge-muted" style={{ textTransform: 'uppercase' }}>{inv.payment_mode}</span></td>
                  <td className="text-right" style={{ fontWeight: 600 }}>{fmtMoney(inv.total)}</td>
                  {isAdmin && <td className="text-right" style={{ color: (inv.profit ?? 0) >= 0 ? 'var(--ok)' : 'var(--danger)', fontWeight: 600 }}>{fmtMoney(inv.profit ?? 0)}</td>}
                  <td className="text-right">
                    <div style={{ display: 'inline-flex', gap: 6 }}>
                      <button className="btn btn-secondary btn-sm" onClick={() => setSelected(inv)}><Eye size={13} /> View</button>
                      <button className="btn btn-soft btn-sm" onClick={() => downloadPdf(`/api/invoices/${inv.id}/receipt`, `${inv.invoice_number}.pdf`)}><Download size={13} /> PDF</button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {selected && (
        <div className="drawer-overlay" onClick={() => setSelected(null)}>
          <div className="drawer" onClick={(e) => e.stopPropagation()}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', paddingBottom: 14, borderBottom: '1px solid var(--border)' }}>
              <div><h3 className="card-title">{selected.invoice_number}</h3><p className="card-desc">{new Date(selected.created_at).toLocaleString()}</p></div>
              <button className="icon-btn" onClick={() => setSelected(null)}><X size={16} /></button>
            </div>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 8, margin: '16px 0', padding: 12, borderRadius: 12, background: 'var(--surface-alt)', fontSize: 12.5 }}>
              <div>Customer: <strong>{selected.customer_name}</strong></div>
              <div>Cashier: <strong>{selected.cashier_name}</strong></div>
              <div>Region: <strong>{selected.region}</strong></div>
              <div>Segment: <strong>{selected.segment}</strong></div>
            </div>
            <div style={{ display: 'grid', gap: 8 }}>
              {selected.items.map((it) => (
                <div key={it.id} style={{ padding: 12, borderRadius: 12, border: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', fontSize: 12.5 }}>
                  <div><div style={{ fontWeight: 600 }}>{it.product_name}</div><div style={{ color: 'var(--text-muted)', fontSize: 11 }}>{it.sku} · Qty {it.quantity} × {fmtMoney(it.unit_price)} · Disc {it.discount_percent}%</div></div>
                  <div style={{ textAlign: 'right', fontWeight: 600 }}>{fmtMoney(it.line_total)}</div>
                </div>
              ))}
            </div>
            <div style={{ marginTop: 18, paddingTop: 14, borderTop: '1px solid var(--border)', display: 'grid', gap: 6, fontSize: 13 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Subtotal</span><span>{fmtMoney(selected.subtotal)}</span></div>
              <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--ok)' }}><span>Discount</span><span>- {fmtMoney(selected.discount)}</span></div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}><span>Tax</span><span>{fmtMoney(selected.tax)}</span></div>
              <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700, fontSize: 16 }}><span>Grand Total</span><span>{fmtMoney(selected.total)}</span></div>
            </div>
            <button className="btn btn-primary" style={{ width: '100%', marginTop: 18 }} onClick={() => downloadPdf(`/api/invoices/${selected.id}/receipt`, `${selected.invoice_number}.pdf`)}>
              <Download size={15} /> Download PDF Receipt
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
