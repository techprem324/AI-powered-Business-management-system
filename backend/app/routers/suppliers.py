from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Product, Supplier, User
from app.schemas import SupplierCreate, SupplierOut, SupplierUpdate
from app.security import get_current_user, require_admin
from app.services.inventory import recalculate_reorder_points

router = APIRouter(prefix="/api/suppliers", tags=["Suppliers"])

@router.get("", response_model=List[SupplierOut])
def list_suppliers(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    counts = dict(db.query(Product.supplier_id, func.count(Product.id)).filter(Product.is_active.is_(True)).group_by(Product.supplier_id).all())
    return [SupplierOut(id=s.id, name=s.name, contact_name=s.contact_name, email=s.email, lead_time_days=s.lead_time_days, product_count=counts.get(s.id, 0)) for s in db.query(Supplier).order_by(Supplier.name).all()]

@router.post("", response_model=SupplierOut, status_code=status.HTTP_201_CREATED)
def create_supplier(payload: SupplierCreate, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    if db.query(Supplier).filter(Supplier.name == payload.name.strip()).first():
        raise HTTPException(status_code=409, detail="Supplier name already exists")
    s = Supplier(name=payload.name.strip(), contact_name=payload.contact_name.strip(), email=payload.email.strip(), lead_time_days=payload.lead_time_days)
    db.add(s); db.commit(); db.refresh(s)
    return SupplierOut(id=s.id, name=s.name, contact_name=s.contact_name, email=s.email, lead_time_days=s.lead_time_days, product_count=0)

@router.put("/{supplier_id}", response_model=SupplierOut)
def update_supplier(supplier_id: int, payload: SupplierUpdate, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    s = db.query(Supplier).filter(Supplier.id == supplier_id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Supplier not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(s, k, v)
    db.flush()
    pids = [p.id for p in db.query(Product.id).filter(Product.supplier_id == s.id).all()]
    recalculate_reorder_points(db, pids); db.commit(); db.refresh(s)
    return SupplierOut(id=s.id, name=s.name, contact_name=s.contact_name, email=s.email, lead_time_days=s.lead_time_days, product_count=len(pids))
