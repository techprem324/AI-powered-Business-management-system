import React, { createContext, useContext, useState } from 'react';
interface ToastItem { id: number; message: string; type: 'ok' | 'error' | 'info'; }
const ToastContext = createContext<{ notify: (msg: string, type?: 'ok' | 'error' | 'info') => void }>({ notify: () => {} });
export const ToastProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const notify = (message: string, type: 'ok' | 'error' | 'info' = 'ok') => {
    const id = Date.now() + Math.random();
    setToasts((p) => [...p, { id, message, type }]);
    setTimeout(() => setToasts((p) => p.filter((t) => t.id !== id)), 3400);
  };
  return (
    <ToastContext.Provider value={{ notify }}>
      {children}
      <div className="toast-stack">{toasts.map((t) => <div key={t.id} className={`toast ${t.type}`}>{t.message}</div>)}</div>
    </ToastContext.Provider>
  );
};
export const useToast = () => useContext(ToastContext);
