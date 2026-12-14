import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, BarChart3, Eye, EyeOff, PackageCheck, ReceiptText, Sparkles } from 'lucide-react';
import { APP_NAME } from '../config';
import { useAuth } from '../context/AuthContext';

export const LoginPage: React.FC = () => {
  const { login } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState('admin@cartiq.demo');
  const [password, setPassword] = useState('Admin@123');
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault(); setError(''); setBusy(true);
    try { await login(email, password); navigate('/'); }
    catch (err: any) { setError(err.message || 'Sign in failed'); }
    finally { setBusy(false); }
  };

  return (
    <div className="auth-split">
      <div className="auth-hero">
        <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
          <div className="brand-logo" style={{ width: 42, height: 42 }}><Sparkles size={20} /></div>
          <div><div style={{ fontSize: 20, fontWeight: 700 }}>{APP_NAME}</div><div style={{ fontSize: 12, opacity: 0.78 }}>AI-Driven Retail ERP & POS</div></div>
        </div>
        <div style={{ maxWidth: 460 }}>
          <h1 style={{ fontSize: 34, lineHeight: 1.18, margin: '0 0 14px', letterSpacing: '-0.03em' }}>One connected counter for billing, stock & profit intelligence.</h1>
          <p style={{ fontSize: 14.5, lineHeight: 1.6, opacity: 0.86, margin: 0 }}>Every sale updates inventory, recalculates reorder points, refreshes executive dashboards, and logs profit estimates in real time.</p>
          <div className="auth-hero-card">
            <div style={{ display: 'grid', gap: 12, fontSize: 13 }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}><ReceiptText size={18} /><span>Smart POS with bulk discounts, category taxes & instant PDF receipts</span></div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}><PackageCheck size={18} /><span>Oversell-proof stock ledger & safety-stock ROP alerts</span></div>
              <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}><BarChart3 size={18} /><span>Profit benchmark, what-if simulator & monthly forecast</span></div>
            </div>
          </div>
        </div>
        <div style={{ fontSize: 12, opacity: 0.7 }}>Retail operations workspace · FastAPI · SQLite · scikit-learn · React + TypeScript</div>
      </div>
      <div className="auth-form-pane">
        <div className="auth-card">
          <h2 style={{ margin: '0 0 4px', fontSize: 22, letterSpacing: '-0.02em' }}>Welcome back</h2>
          <p style={{ margin: '0 0 20px', fontSize: 13, color: 'var(--text-muted)' }}>Sign in to access your {APP_NAME} workspace</p>
          <div className="chip-group" style={{ width: '100%', marginBottom: 20 }}>
            <button type="button" className={`chip ${email === 'admin@cartiq.demo' ? 'active' : ''}`} style={{ flex: 1 }} onClick={() => { setEmail('admin@cartiq.demo'); setPassword('Admin@123'); setError(''); }}>Demo Admin</button>
            <button type="button" className={`chip ${email === 'cashier@cartiq.demo' ? 'active' : ''}`} style={{ flex: 1 }} onClick={() => { setEmail('cashier@cartiq.demo'); setPassword('Cashier@123'); setError(''); }}>Demo Cashier</button>
          </div>
          <form onSubmit={handleSubmit} style={{ display: 'grid', gap: 14 }}>
            <div><label className="field-label">Email address</label><input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></div>
            <div>
              <label className="field-label">Password</label>
              <div style={{ position: 'relative' }}>
                <input className="input" type={showPw ? 'text' : 'password'} value={password} onChange={(e) => setPassword(e.target.value)} style={{ paddingRight: 40 }} required />
                <button type="button" onClick={() => setShowPw((s) => !s)} style={{ position: 'absolute', right: 10, top: '50%', transform: 'translateY(-50%)', border: 'none', background: 'transparent', color: 'var(--text-muted)', cursor: 'pointer' }}>
                  {showPw ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>
            {error && <div className="badge badge-danger" style={{ borderRadius: 10, padding: '9px 12px', fontSize: 12.5 }}>{error}</div>}
            <button className="btn btn-primary" type="submit" disabled={busy} style={{ padding: '11px 16px' }}>{busy ? 'Signing in...' : 'Sign In'}<ArrowRight size={15} /></button>
          </form>
          <p style={{ marginTop: 18, textAlign: 'center', fontSize: 12.5, color: 'var(--text-muted)' }}>New cashier? <Link to="/register" style={{ color: 'var(--primary)', fontWeight: 600, textDecoration: 'none' }}>Create an account</Link></p>
        </div>
      </div>
    </div>
  );
};
