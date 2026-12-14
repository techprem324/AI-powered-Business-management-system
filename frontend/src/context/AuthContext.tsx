import React, { createContext, useContext, useEffect, useState } from 'react';
import { apiFetch, getToken, setToken } from '../api/client';
import { User } from '../types';

interface AuthCtx { user: User | null; loading: boolean; login: (e: string, p: string) => Promise<void>; register: (n: string, e: string, p: string) => Promise<void>; logout: () => void; }
const AuthContext = createContext<AuthCtx | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(() => { const r = localStorage.getItem('cartiq_user'); return r ? JSON.parse(r) : null; });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!getToken()) { setLoading(false); return; }
    apiFetch<User>('/api/auth/me').then((u) => { setUser(u); localStorage.setItem('cartiq_user', JSON.stringify(u)); })
      .catch(() => { setToken(null); localStorage.removeItem('cartiq_user'); setUser(null); })
      .finally(() => setLoading(false));
  }, []);

  const login = async (email: string, password: string) => {
    const res = await apiFetch<{ access_token: string; user: User }>('/api/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) });
    setToken(res.access_token); localStorage.setItem('cartiq_user', JSON.stringify(res.user)); setUser(res.user);
  };
  const register = async (name: string, email: string, password: string) => {
    const res = await apiFetch<{ access_token: string; user: User }>('/api/auth/register', { method: 'POST', body: JSON.stringify({ name, email, password }) });
    setToken(res.access_token); localStorage.setItem('cartiq_user', JSON.stringify(res.user)); setUser(res.user);
  };
  const logout = () => { setToken(null); localStorage.removeItem('cartiq_user'); setUser(null); };

  return <AuthContext.Provider value={{ user, loading, login, register, logout }}>{children}</AuthContext.Provider>;
};
export const useAuth = () => { const c = useContext(AuthContext); if (!c) throw new Error('Missing AuthProvider'); return c; };
