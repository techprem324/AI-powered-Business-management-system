import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { ArrowRight, Sparkles } from 'lucide-react';
import { APP_NAME } from '../config';
import { useAuth } from '../context/AuthContext';

export const RegisterPage: React.FC = () => {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [name, setName] = useState(''); const [email, setEmail] = useState(''); const [password, setPassword] = useState('');
  const [error, setError] = useState(''); const [busy, setBusy] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault(); setError(''); setBusy(true);
    try { await register(name, email, password); navigate('/'); }
    catch (err: any) { setError(err.message || 'Registration failed'); }
    finally { setBusy(false); }
  };

  return (
    <div className="auth-form-pane" style={{ minHeight: '100vh' }}>
      <div className="auth-card">
        <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 18 }}><div className="brand-logo"><Sparkles size={18} /></div><div style={{ fontWeight: 700, fontSize: 16 }}>{APP_NAME}</div></div>
        <h2 style={{ margin: '0 0 4px', fontSize: 21 }}>Create Cashier Account</h2>
        <p style={{ margin: '0 0 20px', fontSize: 13, color: 'var(--text-muted)' }}>Self-registered accounts receive Cashier POS access by default.</p>
        <form onSubmit={handleSubmit} style={{ display: 'grid', gap: 14 }}>
          <div><label className="field-label">Full Name</label><input className="input" value={name} onChange={(e) => setName(e.target.value)} required minLength={2} /></div>
          <div><label className="field-label">Email</label><input className="input" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required /></div>
          <div><label className="field-label">Password (min 6 chars)</label><input className="input" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required minLength={6} /></div>
          {error && <div className="badge badge-danger" style={{ borderRadius: 10, padding: '9px 12px', fontSize: 12.5 }}>{error}</div>}
          <button className="btn btn-primary" type="submit" disabled={busy}>{busy ? 'Creating...' : 'Create Account'}<ArrowRight size={15} /></button>
        </form>
        <p style={{ marginTop: 18, textAlign: 'center', fontSize: 12.5, color: 'var(--text-muted)' }}>Already have an account? <Link to="/login" style={{ color: 'var(--primary)', fontWeight: 600, textDecoration: 'none' }}>Sign in</Link></p>
      </div>
    </div>
  );
};
