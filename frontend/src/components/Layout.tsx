import React, { useState } from 'react';
import { NavLink, Outlet, useLocation } from 'react-router-dom';
import { BrainCircuit, ChevronLeft, ChevronRight, FileText, LayoutDashboard, LogOut, Moon, Package, ReceiptText, Sparkles, Sun, Truck } from 'lucide-react';
import { APP_NAME, APP_TAGLINE } from '../config';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const ALL_NAV = [
  { to: '/', label: 'Dashboard', icon: LayoutDashboard, adminOnly: false, end: true },
  { to: '/billing', label: 'Billing / POS', icon: ReceiptText, adminOnly: false, end: false },
  { to: '/invoices', label: 'Invoices', icon: FileText, adminOnly: false, end: false },
  { to: '/inventory', label: 'Inventory', icon: Package, adminOnly: false, end: false },
  { to: '/suppliers', label: 'Suppliers', icon: Truck, adminOnly: false, end: false },
  { to: '/insights', label: 'AI Insights', icon: BrainCircuit, adminOnly: true, end: false },
];

export const Layout: React.FC = () => {
  const { user, logout } = useAuth();
  const { theme, toggle } = useTheme();
  const [collapsed, setCollapsed] = useState(false);
  const location = useLocation();
  const navItems = ALL_NAV.filter((n) => !n.adminOnly || user?.role === 'admin');
  const current = navItems.find((n) => (n.end ? location.pathname === n.to : location.pathname.startsWith(n.to))) || navItems[0];

  return (
    <div className="app-shell">
      <aside className={`sidebar ${collapsed ? 'collapsed' : ''}`}>
        <div className="brand-row">
          <div className="brand-left">
            <div className="brand-logo"><Sparkles size={18} /></div>
            {!collapsed && <div><div className="brand-title">{APP_NAME}</div><div className="brand-sub">Smart Retail ERP</div></div>}
          </div>
          <button className="icon-btn" style={{ width: 28, height: 28 }} onClick={() => setCollapsed((c) => !c)}>
            {collapsed ? <ChevronRight size={15} /> : <ChevronLeft size={15} />}
          </button>
        </div>
        <nav className="nav-list">
          {navItems.map(({ to, label, icon: Icon, end }) => (
            <NavLink key={to} to={to} end={end} className={({ isActive }) => `nav-link ${isActive ? 'active' : ''}`} title={collapsed ? label : undefined}>
              <Icon size={18} />{!collapsed && <span>{label}</span>}
            </NavLink>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="user-pill">
            <div className="avatar">{user?.name?.slice(0, 2).toUpperCase() || 'BP'}</div>
            {!collapsed && (
              <div style={{ minWidth: 0, flex: 1 }}>
                <div style={{ fontSize: 12.5, fontWeight: 600, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>{user?.name}</div>
                <div style={{ fontSize: 11, color: 'var(--primary)', fontWeight: 600, textTransform: 'capitalize' }}>{user?.role}</div>
              </div>
            )}
          </div>
          <button className="btn btn-secondary btn-sm" style={{ width: '100%', marginTop: 10 }} onClick={logout}>
            <LogOut size={14} />{!collapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>
      <div className="main-area">
        <header className="topbar">
          <div><h1 className="topbar-title">{current?.label || 'Workspace'}</h1><p className="topbar-sub">{APP_TAGLINE}</p></div>
          <div className="topbar-actions">
            <span className="live-pill"><span className="live-dot" />Real-Time Sync</span>
            <button className="icon-btn" onClick={toggle} title="Toggle light/dark theme">{theme === 'light' ? <Moon size={16} /> : <Sun size={16} />}</button>
          </div>
        </header>
        <main className="page-content"><Outlet /></main>
      </div>
    </div>
  );
};
