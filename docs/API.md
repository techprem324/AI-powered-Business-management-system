# CartIQ — REST API Reference

Base URL: `http://127.0.0.1:8000` (Interactive Swagger UI at `/docs`). All protected endpoints accept `Authorization: Bearer <JWT>`.

- `GET /api/health` — liveness & table counts
- `POST /api/auth/login`, `POST /api/auth/register`, `GET /api/auth/me`
- `GET/POST /api/users`, `PATCH /api/users/{id}` (Admin)
- `GET/POST /api/products`, `GET /api/products/meta`, `GET/PUT/DELETE /api/products/{id}`
- `GET/POST /api/suppliers`, `PUT /api/suppliers/{id}`
- `GET/POST /api/customers`
- `GET /api/billing/rules`, `POST /api/invoices` (atomic, supports `Idempotency-Key`), `GET /api/invoices`, `GET /api/invoices/{id}`, `GET /api/invoices/{id}/receipt` (PDF)
- `GET /api/inventory`, `/summary`, `/alerts`, `/movements`, `POST /api/inventory/{id}/restock`, `/adjust`, `/recalculate`
- `GET /api/dashboard/summary?range=30d` (Admin), `GET /api/dashboard/me` (Cashier)
- `GET /api/ml/overview`, `/forecast`, `/predictions-log`, `POST /api/ml/predict-profit`, `/retrain` (Admin)
