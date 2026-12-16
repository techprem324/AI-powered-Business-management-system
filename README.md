# CartIQ

**AI-Driven Retail ERP, POS, Inventory & Profit Intelligence**

CartIQ is a full-stack retail operations system that connects billing, inventory, invoicing, suppliers, dashboards, and machine-learning profit intelligence in one local application.

> The original setup-focused README is preserved unchanged at [README_SETUP.md](README_SETUP.md).

![CartIQ live dashboard](docs/screenshots/dashboard-live.png)

## What CartIQ Does

- **Smart Billing / POS** — product search, category filtering, GST/tax handling, bulk discounts, invoice generation, and oversell prevention.
- **Live Inventory** — atomic stock deductions, audit movements, reorder points, safety stock, and stock-status alerts.
- **Invoices** — searchable transaction history and receipt generation.
- **Supplier Management** — supplier records and lead-time data used by inventory calculations.
- **Executive Dashboard** — real-time sales, net profit, invoice count, low-stock alerts, and recent transactions.
- **AI Insights** — model benchmark, feature importance, monthly forecast, predicted-vs-actual analysis, and what-if profit simulation.
- **Role-Based Access** — admin and cashier workspaces with protected API routes.

## Live Website Screenshots

### Login Workspace

![CartIQ login](docs/screenshots/login.png)

## Technology

| Layer | Technology |
|---|---|
| Frontend | React 18, TypeScript, Vite |
| Backend | Python, FastAPI, SQLAlchemy |
| Database | SQLite |
| Machine Learning | pandas, NumPy, scikit-learn, joblib |
| Authentication | JWT-style bearer tokens, password hashing |
| Reports | ReportLab PDF receipts |

## Project Structure

```text
CartIQ/
├── backend/
│   ├── app/              FastAPI routes, models, schemas, auth, services
│   ├── ml/               Dataset, training, evaluation, model artifacts
│   ├── requirements.txt  Python dependencies
│   └── .env.example      Backend environment template
├── frontend/
│   ├── src/
│   │   ├── pages/        Dashboard, POS, invoices, inventory, suppliers, insights
│   │   ├── components/   Shared UI components
│   │   ├── context/      Auth, theme, toast providers
│   │   └── api/          Frontend API client
│   └── package.json
├── scripts/              Windows and Unix setup/start helpers
├── docs/                 API, architecture, ML methodology, viva guide
└── README_SETUP.md       Original setup-focused README preserved unchanged
```

## Run Locally

### Windows

```powershell
# First-time setup only (installs dependencies and prepares the local database)
.\scripts\setup.ps1

# Start/reopen CartIQ from any VS Code terminal
powershell -NoProfile -ExecutionPolicy Bypass -File "D:\AI Business project\CartIQ\scripts\start.ps1"
```

The start command waits until the backend health endpoint and the frontend API proxy are ready before opening the website. If either server fails, check its PowerShell window for the startup error.

### macOS / Linux

```bash
bash scripts/setup.sh
bash scripts/start.sh
```

The helper scripts create the local environments, install dependencies, train/load the ML artifacts, seed the SQLite database, start both servers, and open the app.

- Frontend: http://127.0.0.1:5173
- Backend: http://127.0.0.1:8000
- API docs: http://127.0.0.1:8000/docs

## Demo Accounts

| Role | Email | Password |
|---|---|---|
| **Admin** | `admin@cartiq.demo` | `Admin@123` |
| **Cashier** | `cashier@cartiq.demo` | `Cashier@123` |

## Machine Learning Results

The project trains and compares multiple models for line-level profit prediction and monthly profit forecasting.

### Line-Level Profit Prediction

| Model | RMSE | MAE | R² |
|---|---:|---:|---:|
| Linear Regression | $227.85 | $136.69 | **0.6378** |
| Random Forest | $87.01 | $34.61 | **0.9472** |
| Gradient Boosting | $66.51 | $28.57 | **0.9691** |

### Monthly Profit Forecast

Random Forest beats the naive last-month baseline on the 12-month walk-forward backtest:

| Model | RMSE | MAE |
|---|---:|---:|
| Naive (Last Month) | $6,316.99 | $5,485.82 |
| Seasonal Naive (Lag 12) | $4,714.69 | $4,391.82 |
| Linear Regression | $5,811.85 | $4,386.25 |
| Random Forest | $4,666.51 | $3,705.08 |
| Gradient Boosting | $5,347.82 | $4,288.85 |

## Detailed Documentation

- [Original setup README](README_SETUP.md)
- [API documentation](docs/API.md)
- [ML methodology](docs/ML_METHODOLOGY.md)
- [Project plan](PLAN.md)
- [Viva guide](docs/VIVA_GUIDE.md)

## Sharing on Another Local Machine

The project is designed to run locally without Netlify, Vercel, or another external deployment service.

1. Share the repository or a ZIP containing the source.
2. Do not share `backend/.venv`, `frontend/node_modules`, `backend/cartiq.db`, or build output.
3. Install Python 3.10+ and Node.js 18+.
4. Run the setup script once, then run the start script.

For the exact original setup instructions, see [README_SETUP.md](README_SETUP.md).
