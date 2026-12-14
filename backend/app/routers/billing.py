from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Response, status
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models import Invoice, User
from app.schemas import InvoiceCreate
from app.security import get_current_user
from app.services.billing import create_invoice_atomic, get_billing_rules, serialize_invoice
from app.services.receipt_pdf import build_receipt_pdf

router = APIRouter(prefix="/api", tags=["Billing"])

@router.get("/billing/rules")
def billing_rules(_user: User = Depends(get_current_user)):
    return get_billing_rules()

@router.post("/invoices", status_code=status.HTTP_201_CREATED)
def create_invoice(
    payload: InvoiceCreate,
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    inv = create_invoice_atomic(db, payload, current_user, idempotency_key=idempotency_key)
    return serialize_invoice(inv, include_profit=(current_user.role == "admin"))

@router.get("/invoices")
def list_invoices(
    search: Optional[str] = None, page: int = Query(1, ge=1), page_size: int = Query(25, ge=1, le=100),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Invoice).options(joinedload(Invoice.cashier), joinedload(Invoice.customer), joinedload(Invoice.items))
    if current_user.role != "admin":
        q = q.filter(Invoice.cashier_id == current_user.id)
    if search:
        q = q.filter(Invoice.invoice_number.ilike(f"%{search.strip()}%"))
    total = q.count()
    invs = q.order_by(Invoice.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size, "items": [serialize_invoice(i, include_profit=(current_user.role == "admin")) for i in invs]}

@router.get("/invoices/{invoice_id}")
def get_invoice(invoice_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    inv = db.query(Invoice).options(joinedload(Invoice.cashier), joinedload(Invoice.customer), joinedload(Invoice.items)).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if current_user.role != "admin" and inv.cashier_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return serialize_invoice(inv, include_profit=(current_user.role == "admin"))

@router.get("/invoices/{invoice_id}/receipt")
def download_receipt(invoice_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    inv = db.query(Invoice).options(joinedload(Invoice.cashier), joinedload(Invoice.customer), joinedload(Invoice.items)).filter(Invoice.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if current_user.role != "admin" and inv.cashier_id != current_user.id:
        raise HTTPException(status_code=403, detail="Access denied")
    return Response(content=build_receipt_pdf(inv), media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="{inv.invoice_number}.pdf"'})
