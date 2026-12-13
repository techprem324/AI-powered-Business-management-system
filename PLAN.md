# PLAN.md — CartIQ Design & Build Blueprint

- **Architecture:** React 18 + TypeScript + Vite + Recharts + Pure CSS (Light/Dark) -> FastAPI + SQLAlchemy 2 + PyJWT -> SQLite (`cartiq.db`) + Offline-Trained `scikit-learn` (`joblib`).
- **Database (9 Tables):** `users`, `suppliers`, `products`, `customers`, `invoices`, `invoice_items`, `stock_movements`, `predictions_log`, `app_settings`.
- **Business Rules:** Bulk discounts (10+ qty -> 5%, 20+ qty -> 10%), role-capped extra discounts (10% Cashier, 20% Admin), category tax (Office Supplies 5%, Furniture 8%, Technology 10%), atomic SQL stock guard (`UPDATE products SET current_stock = current_stock - :q WHERE id = :pid AND current_stock >= :q`), idempotent checkout (`Idempotency-Key`), and statistical Reorder Point (`ROP = ceil(d_bar * L + 1.65 * sigma_d * sqrt(L))`, floor 3).
