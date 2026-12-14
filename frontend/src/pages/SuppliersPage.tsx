import React, { useEffect, useState } from 'react';
import { Edit2, Plus, Truck, X } from 'lucide-react';
import { apiFetch } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';
import { Supplier } from '../types';

export const SuppliersPage: React.FC = () => {
  const { user } = useAuth();
  const { notify } = useToast();
  const isAdmin = user?.role === 'admin';
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [editing, setEditing] = useState<Supplier | null>(null);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ name: '', contact_name: '', email: '', lead_time_days: 7 });

  const load = () => apiFetch<Supplier[]>('/api/suppliers').then(setSuppliers);
  useEffect(() => { load(); }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editing) {
        await apiFetch(`/api/suppliers/${editing.id}`, { method: 'PUT', body: JSON.stringify({ ...form, lead_time_days: Number(form.lead_time_days) }) });
        notify('Supplier updated & ROPs recalculated', 'ok');
        setEditing(null);
      } else {
        await apiFetch('/api/suppliers', { method: 'POST', body: JSON.stringify({ ...form, lead_time_days: Number(form.lead_time_days) }) });
        notify('Supplier created', 'ok');
        setShowAdd(false);
      }
      setForm({ name: '', contact_name: '', email: '', lead_time_days: 7 });
      load();
    } catch (err: any) { notify(err.message, 'error'); }
  };

  return (
    <div className="page-enter" style={{ display: 'grid', gap: 18 }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <p className="card-desc">Supplier lead times feed directly into the statistical Reorder Point (ROP) formula.</p>
        {isAdmin && <button className="btn btn-primary btn-sm" onClick={() => { setEditing(null); setForm({ name: '', contact_name: '', email: '', lead_time_days: 7 }); setShowAdd(true); }}><Plus size={14} /> Add Supplier</button>}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(290px, 1fr))', gap: 16 }}>
        {suppliers.map((s) => (
          <div key={s.id} className="card card-hover">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
                <div className="kpi-icon" style={{ background: 'var(--primary-soft)', color: 'var(--primary)' }}><Truck size={18} /></div>
                <div><div style={{ fontWeight: 700, fontSize: 14 }}>{s.name}</div><div style={{ fontSize: 12, color: 'var(--text-muted)' }}>{s.contact_name}</div></div>
              </div>
              {isAdmin && (
                <button className="icon-btn" style={{ width: 30, height: 30 }} onClick={() => { setEditing(s); setForm({ name: s.name, contact_name: s.contact_name, email: s.email, lead_time_days: s.lead_time_days }); }}>
                  <Edit2 size={13} />
                </button>
              )}
            </div>
            <div style={{ marginTop: 14, paddingTop: 12, borderTop: '1px solid var(--border)', display: 'flex', justifyContent: 'space-between', fontSize: 12.5 }}>
              <span style={{ color: 'var(--text-muted)' }}>{s.email}</span>
              <span className="badge badge-primary">{s.lead_time_days}d lead · {s.product_count} SKUs</span>
            </div>
          </div>
        ))}
      </div>

      {(showAdd || editing) && (
        <div className="overlay" onClick={() => { setShowAdd(false); setEditing(null); }}>
          <form className="modal" style={{ maxWidth: 430, padding: 22 }} onClick={(e) => e.stopPropagation()} onSubmit={handleSave}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 14 }}><h3 className="card-title">{editing ? 'Edit Supplier' : 'Add Supplier'}</h3><button type="button" className="icon-btn" onClick={() => { setShowAdd(false); setEditing(null); }}><X size={15} /></button></div>
            <div style={{ display: 'grid', gap: 12 }}>
              <div><label className="field-label">Company Name</label><input className="input" required value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} /></div>
              <div><label className="field-label">Contact Person</label><input className="input" required value={form.contact_name} onChange={(e) => setForm({ ...form, contact_name: e.target.value })} /></div>
              <div><label className="field-label">Email</label><input className="input" type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} /></div>
              <div><label className="field-label">Lead Time (Days)</label><input className="input" type="number" min={1} max={90} required value={form.lead_time_days} onChange={(e) => setForm({ ...form, lead_time_days: Number(e.target.value) })} /></div>
            </div>
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8, marginTop: 18 }}>
              <button type="button" className="btn btn-secondary" onClick={() => { setShowAdd(false); setEditing(null); }}>Cancel</button>
              <button type="submit" className="btn btn-primary">Save</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
};
