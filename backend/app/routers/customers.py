from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import Customer, User
from app.schemas import CustomerCreate, CustomerOut
from app.security import get_current_user

router = APIRouter(prefix="/api/customers", tags=["Customers"])

@router.get("", response_model=List[CustomerOut])
def list_customers(search: Optional[str] = None, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    q = db.query(Customer)
    if search:
        s = f"%{search.strip()}%"
        q = q.filter((Customer.name.ilike(s)) | (Customer.code.ilike(s)))
    return q.order_by(Customer.name).limit(50).all()

@router.post("", response_model=CustomerOut, status_code=status.HTTP_201_CREATED)
def create_customer(payload: CustomerCreate, db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    c = Customer(code=f"CU-{uuid.uuid4().hex[:5].upper()}", name=payload.name.strip(), segment=payload.segment, loyalty_points=0)
    db.add(c); db.commit(); db.refresh(c)
    return c
