import React, { useState } from 'react';
import { CheckCircle2, Download, X } from 'lucide-react';
import { downloadPdf, fmtMoney } from '../api/client';
import { Invoice } from '../types';

export const ReceiptModal: React.FC<{ invoice: Invoice; onClose: () => void }> = ({ invoice, onClose }) => {
  const [downloading, setDownloading] = useState(false);
  const handleDownload = async () => {
    setDownloading(true);
    try { await downloadPdf(`/api/invoices/${invoice.id}/receipt`, `${invoice.invoice_number}.pdf`); }
    finally { setDownloading(false); }
  };

  return (
    <div className="overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <div style={{ padding: '18px 22px', borderBottom: '1px solid var(--border)', background: 'var(--ok-soft)', display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
            <CheckCircle2 size={22} color="var(--ok)" />
            <div><div style={{ fontWeight: 700, fontSize: 15 }}>Sale Completed Atomically</div><div style={{ fontSize: 12, color: 'var(--text-muted)' }}>{invoice.invoice_number} · Stock, ledger, ROP & AI log updated</div></div>
          </div>
          <button className="icon-btn" onClick={onClose}><X size={16} /></button>
        </div>
        <div style={{ padding: 22 }}>
          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 10, padding: 14, borderRadius: 12, background: 'var(--surface-alt)', fontSize: 12.5, marginBottom: 16 }}>
            <div><span style={{ color: 'var(--text-muted)' }}>Customer:</span> <strong>{invoice.customer_name}</strong></div>
            <div><span style={{ color: 'var(--text-muted)' }}>Payment:</span> <strong style={{ textTransform: 'uppercase' }}>{invoice.payment_mode}</strong></div>
            <div><span style={{ color: 'var(--text-muted)' }}>Region / Segment:</span> <strong>{invoice.region} / {invoice.segment}</strong></div>
            <div><span style={{ color: 'var(--text-muted)' }}>Cashier:</span> <strong>{invoice.cashier_name}</strong></div>
          </div>
          <div className="table-wrap" style={{ border: '1px solid var(--border)', borderRadius: 12 }}>
            <table className="data-table">
              <thead><tr><th>Item</th><th className="text-right">Qty</th><th className="text-right">Disc</th><th className="text-right">Net</th></tr></thead>
              <tbody>
                {invoice.items.map((it) => (
                  <tr key={it.id}>
                    <td><div style={{ fontWeight: 600 }}>{it.product_name}</div><div style={{ fontSize: 11, color: 'var(--text-muted)' }}>{it.sku}</div></td>
                    <td className="text-right">{it.quantity}</td>
                    <td className="text-right">{it.discount_percent}%</td>
                    <td className="text-right" style={{ fontWeight: 600 }}>{fmtMoney(it.line_total)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div style={{ marginTop: 16, display: 'flex', flexDirection: 'column', gap: 6, fontSize: 13.5 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-muted)' }}><span>Subtotal</span><span>{fmtMoney(invoice.subtotal)}</span></div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--ok)' }}><span>Discount</span><span>- {fmtMoney(invoice.discount)}</span></div>
            <div style={{ display: 'flex', justifyContent: 'space-between', color: 'var(--text-muted)' }}><span>Category Tax</span><span>{fmtMoney(invoice.tax)}</span></div>
            <div style={{ display: 'flex', justifyContent: 'space-between', fontWeight: 700, fontSize: 16, paddingTop: 10, borderTop: '1px solid var(--border)' }}><span>Grand Total</span><span>{fmtMoney(invoice.total)}</span></div>
          </div>
          <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 10, marginTop: 22 }}>
            <button className="btn btn-secondary" onClick={onClose}>Close</button>
            <button className="btn btn-primary" disabled={downloading} onClick={handleDownload}><Download size={15} />{downloading ? 'Downloading...' : 'Download PDF Receipt'}</button>
          </div>
        </div>
      </div>
    </div>
  );
};
