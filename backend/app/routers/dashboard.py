from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import User
from app.security import get_current_user, require_admin
from app.services.analytics import get_admin_dashboard, get_cashier_dashboard

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])

@router.get("/summary")
def dashboard_summary(range: str = Query("30d", pattern="^(7d|30d|90d|365d|all)$"), db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    return get_admin_dashboard(db, range_key=range)

@router.get("/me")
def dashboard_me(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return get_cashier_dashboard(db, current_user)
