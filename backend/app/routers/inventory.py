from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models import Product, StockMovement, User
from app.schemas import AdjustStockRequest, RestockRequest
from app.security import get_current_user, require_admin
from app.services.inventory import get_demand_stats_map, recalculate_reorder_points, serialize_inventory_item

router = APIRouter(prefix="/api/inventory", tags=["Inventory"])

@router.get("/summary")
def inventory_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    products = db.query(Product).filter(Product.is_active.is_(True)).all()
    out_c = sum(1 for p in products if p.current_stock <= 0)
    low_c = sum(1 for p in products if 0 < p.current_stock <= p.reorder_level)
    res = {"total_skus": len(products), "total_units": sum(p.current_stock for p in products), "low_stock_count": low_c, "out_of_stock_count": out_c, "healthy_count": len(products) - low_c - out_c}
    if current_user.role == "admin":
        res["stock_cost_value"] = round(sum(p.current_stock * p.cost_price for p in products), 2)
        res["stock_retail_value"] = round(sum(p.current_stock * p.selling_price for p in products), 2)
    return res

@router.get("")
def list_inventory(search: Optional[str] = None, category: Optional[str] = None, status_filter: Optional[str] = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    q = db.query(Product).options(joinedload(Product.supplier)).filter(Product.is_active.is_(True))
    if category and category != "All":
        q = q.filter(Product.category == category)
    if search:
        s = f"%{search.strip()}%"
        q = q.filter((Product.name.ilike(s)) | (Product.sku.ilike(s)))
    prods = q.order_by(Product.name).all()
    stats = get_demand_stats_map(db, [p.id for p in prods])
    items = [serialize_inventory_item(p, *stats.get(p.id, (0.0, 0.0)), include_cost=(current_user.role == "admin")) for p in prods]
    if status_filter and status_filter != "all":
        items = [x for x in items if x["status"] == status_filter]
    return {"items": items, "total": len(items)}

@router.get("/alerts")
def inventory_alerts(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    prods = db.query(Product).options(joinedload(Product.supplier)).filter(Product.is_active.is_(True)).all()
    stats = get_demand_stats_map(db, [p.id for p in prods])
    items = [serialize_inventory_item(p, *stats.get(p.id, (0.0, 0.0)), include_cost=(current_user.role == "admin")) for p in prods]
    alerts = sorted([x for x in items if x["status"] in ("out", "low")], key=lambda x: (0 if x["status"] == "out" else 1, x["current_stock"] - x["reorder_level"]))
    return {"items": alerts, "total": len(alerts)}

@router.get("/movements")
def inventory_movements(product_id: Optional[int] = None, reason: Optional[str] = None, limit: int = Query(60, ge=1, le=200), db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    q = db.query(StockMovement).options(joinedload(StockMovement.product), joinedload(StockMovement.user))
    if product_id:
        q = q.filter(StockMovement.product_id == product_id)
    if reason and reason != "all":
        q = q.filter(StockMovement.reason == reason)
    rows = q.order_by(StockMovement.created_at.desc(), StockMovement.id.desc()).limit(limit).all()
    return {"items": [{"id": m.id, "product_id": m.product_id, "product_name": m.product.name if m.product else "Unknown", "sku": m.product.sku if m.product else "-", "change_qty": m.change_qty, "balance_after": m.balance_after, "reason": m.reason, "invoice_id": m.invoice_id, "user_name": m.user.name if m.user else "System", "note": m.note, "created_at": m.created_at} for m in rows]}

@router.post("/{product_id}/restock")
def restock_product(product_id: int, payload: RestockRequest, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    prod = db.query(Product).options(joinedload(Product.supplier)).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    prod.current_stock += payload.quantity
    db.add(StockMovement(product_id=prod.id, change_qty=payload.quantity, balance_after=prod.current_stock, reason="restock", user_id=admin.id, note=payload.note or "Restock received", created_at=datetime.utcnow()))
    db.commit(); db.refresh(prod)
    stats = get_demand_stats_map(db, [prod.id])
    return serialize_inventory_item(prod, *stats.get(prod.id, (0.0, 0.0)), include_cost=True)

@router.post("/{product_id}/adjust")
def adjust_stock(product_id: int, payload: AdjustStockRequest, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    prod = db.query(Product).options(joinedload(Product.supplier)).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    new_stock = prod.current_stock + payload.delta
    if new_stock < 0:
        raise HTTPException(status_code=400, detail="Adjustment would make stock negative")
    prod.current_stock = new_stock
    db.add(StockMovement(product_id=prod.id, change_qty=payload.delta, balance_after=new_stock, reason="adjustment", user_id=admin.id, note=payload.note, created_at=datetime.utcnow()))
    db.commit(); db.refresh(prod)
    stats = get_demand_stats_map(db, [prod.id])
    return serialize_inventory_item(prod, *stats.get(prod.id, (0.0, 0.0)), include_cost=True)

@router.post("/recalculate")
def recalculate_all_rop(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    count = recalculate_reorder_points(db); db.commit()
    return {"recalculated": count}
