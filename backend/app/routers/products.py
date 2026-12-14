from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models import Product, StockMovement, Supplier, User
from app.schemas import ProductCreate, ProductUpdate
from app.security import get_current_user, require_admin
from app.services.inventory import get_demand_stats_map, recalculate_reorder_points, serialize_inventory_item

router = APIRouter(prefix="/api/products", tags=["Products"])

@router.get("/meta")
def products_meta(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    rows = db.query(Product.category, Product.sub_category).filter(Product.is_active.is_(True)).distinct().all()
    sub_by_cat: dict[str, list[str]] = {}
    for c, sc in rows:
        sub_by_cat.setdefault(c, []).append(sc)
    return {"categories": sorted(sub_by_cat.keys()), "sub_categories_by_category": {k: sorted(set(v)) for k, v in sub_by_cat.items()}}

@router.get("")
def list_products(
    search: Optional[str] = None, category: Optional[str] = None, in_stock_only: bool = False,
    page: int = Query(1, ge=1), page_size: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user),
):
    q = db.query(Product).options(joinedload(Product.supplier)).filter(Product.is_active.is_(True))
    if category and category != "All":
        q = q.filter(Product.category == category)
    if in_stock_only:
        q = q.filter(Product.current_stock > 0)
    if search:
        s = f"%{search.strip()}%"
        q = q.filter((Product.name.ilike(s)) | (Product.sku.ilike(s)) | (Product.sub_category.ilike(s)))
    total = q.count()
    items = q.order_by(Product.name).offset((page - 1) * page_size).limit(page_size).all()
    stats = get_demand_stats_map(db, [p.id for p in items])
    return {"total": total, "page": page, "page_size": page_size, "items": [serialize_inventory_item(p, *stats.get(p.id, (0.0, 0.0)), include_cost=(current_user.role == "admin")) for p in items]}

@router.get("/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    prod = db.query(Product).options(joinedload(Product.supplier)).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    stats = get_demand_stats_map(db, [prod.id])
    return serialize_inventory_item(prod, *stats.get(prod.id, (0.0, 0.0)), include_cost=(current_user.role == "admin"))

@router.post("", status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db), admin: User = Depends(require_admin)):
    sku = payload.sku.strip().upper()
    if db.query(Product).filter(Product.sku == sku).first():
        raise HTTPException(status_code=409, detail=f"SKU '{sku}' already exists")
    if not db.query(Supplier).filter(Supplier.id == payload.supplier_id).first():
        raise HTTPException(status_code=404, detail="Supplier not found")
    prod = Product(sku=sku, name=payload.name.strip(), category=payload.category.strip(), sub_category=payload.sub_category.strip(), cost_price=payload.cost_price, selling_price=payload.selling_price, current_stock=payload.current_stock, reorder_level=5, supplier_id=payload.supplier_id, is_active=True)
    db.add(prod); db.flush()
    db.add(StockMovement(product_id=prod.id, change_qty=payload.current_stock, balance_after=payload.current_stock, reason="initial", user_id=admin.id, note="Initial stock", created_at=datetime.utcnow()))
    recalculate_reorder_points(db, [prod.id]); db.commit(); db.refresh(prod)
    return serialize_inventory_item(prod, 0.0, 0.0, include_cost=True)

@router.put("/{product_id}")
def update_product(product_id: int, payload: ProductUpdate, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    prod = db.query(Product).options(joinedload(Product.supplier)).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(prod, k, v)
    recalculate_reorder_points(db, [prod.id]); db.commit(); db.refresh(prod)
    stats = get_demand_stats_map(db, [prod.id])
    return serialize_inventory_item(prod, *stats.get(prod.id, (0.0, 0.0)), include_cost=True)

@router.delete("/{product_id}")
def archive_product(product_id: int, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    prod = db.query(Product).filter(Product.id == product_id).first()
    if not prod:
        raise HTTPException(status_code=404, detail="Product not found")
    prod.is_active = False; db.commit()
    return {"status": "archived", "id": product_id}
