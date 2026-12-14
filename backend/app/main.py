from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from app.config import APP_NAME, APP_VERSION
from app.database import Base, engine, get_db
from app.models import Invoice, Product, User
from app.routers import auth, billing, customers, dashboard, inventory, ml, products, suppliers, users
from app.seed import seed_database
from app.services.ml_service import ensure_models_loaded


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    ensure_models_loaded()
    seed_database()
    yield


app = FastAPI(title=APP_NAME, description="Smart Billing · Inventory Control · Profit Prediction", version=APP_VERSION, lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
for r in (auth.router, users.router, products.router, suppliers.router, customers.router, billing.router, inventory.router, dashboard.router, ml.router):
    app.include_router(r)

@app.get("/api/health", tags=["Health"])
def health(db: Session = Depends(get_db)):
    return {"status": "ok", "app": APP_NAME, "version": APP_VERSION, "counts": {"products": db.query(Product).filter(Product.is_active.is_(True)).count(), "invoices": db.query(Invoice).count(), "users": db.query(User).count()}}
