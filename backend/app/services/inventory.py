import math
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload
from app.models import Invoice, InvoiceItem, Product

Z_SERVICE_95 = 1.65
ROP_FLOOR = 3
TRAILING_DAYS = 365


def compute_rop_from_stats(avg_daily_demand: float, std_daily_demand: float, lead_time_days: int) -> tuple[int, int]:
    L = max(1, int(lead_time_days))
    d_bar = max(0.0, float(avg_daily_demand))
    sigma_d = max(0.0, float(std_daily_demand))
    safety_stock = Z_SERVICE_95 * sigma_d * math.sqrt(L)
    rounded_safety_stock = int(math.ceil(safety_stock))
    raw_rop = int(math.ceil(d_bar * L)) + rounded_safety_stock
    return rounded_safety_stock, max(ROP_FLOOR, raw_rop)


def get_demand_stats_map(db: Session, product_ids: Optional[List[int]] = None) -> Dict[int, tuple[float, float]]:
    product_q = db.query(Product).filter(Product.is_active.is_(True))
    if product_ids is not None:
        if not product_ids:
            return {}
        product_q = product_q.filter(Product.id.in_(product_ids))

    stats: Dict[int, tuple[float, float]] = {}
    historical_ids: List[int] = []
    for product in product_q.all():
        if product.avg_daily_demand is not None and product.demand_std is not None:
            stats[product.id] = (float(product.avg_daily_demand), float(product.demand_std))
        else:
            historical_ids.append(product.id)

    if not historical_ids:
        return stats

    cutoff = datetime.utcnow() - timedelta(days=TRAILING_DAYS)
    q = (
        db.query(
            InvoiceItem.product_id,
            func.date(Invoice.created_at).label("sale_day"),
            func.sum(InvoiceItem.quantity).label("day_qty"),
        )
        .join(Invoice, Invoice.id == InvoiceItem.invoice_id)
        .filter(Invoice.created_at >= cutoff)
        .filter(InvoiceItem.product_id.in_(historical_ids))
    )

    rows = q.group_by(InvoiceItem.product_id, func.date(Invoice.created_at)).all()
    by_product: Dict[int, List[float]] = {}
    for pid, _day, day_qty in rows:
        by_product.setdefault(pid, []).append(float(day_qty))

    for pid, day_qtys in by_product.items():
        d_bar = sum(day_qtys) / TRAILING_DAYS
        sum_sq = sum((q_val - d_bar) ** 2 for q_val in day_qtys) + (TRAILING_DAYS - len(day_qtys)) * (d_bar ** 2)
        stats[pid] = (d_bar, math.sqrt(sum_sq / TRAILING_DAYS))
    return stats


def recalculate_reorder_points(db: Session, product_ids: Optional[List[int]] = None) -> int:
    q = db.query(Product).options(joinedload(Product.supplier)).filter(Product.is_active.is_(True))
    if product_ids is not None:
        if not product_ids:
            return 0
        q = q.filter(Product.id.in_(product_ids))
    products = q.all()
    stats_map = get_demand_stats_map(db, [p.id for p in products])
    for p in products:
        d_bar, sigma_d = stats_map.get(p.id, (0.0, 0.0))
        lead_time = p.supplier.lead_time_days if p.supplier else 7
        _, rop = compute_rop_from_stats(d_bar, sigma_d, lead_time)
        p.reorder_level = rop
    return len(products)


def stock_status(current_stock: int, reorder_level: int) -> str:
    if current_stock <= 0:
        return "out"
    if current_stock <= reorder_level:
        return "low"
    return "ok"


def serialize_inventory_item(product: Product, d_bar: float, sigma_d: float, include_cost: bool = True) -> dict:
    lead_time = product.supplier.lead_time_days if product.supplier else 7
    safety_stock, _ = compute_rop_from_stats(d_bar, sigma_d, lead_time)
    status = stock_status(product.current_stock, product.reorder_level)
    days_of_cover = round(product.current_stock / d_bar, 1) if d_bar > 0.001 else None
    max_level = (2 * product.reorder_level) + int(math.ceil(30.0 * d_bar))
    suggested_order = max(0, max_level - product.current_stock) if status in ("out", "low") else 0

    data = {
        "id": product.id, "sku": product.sku, "name": product.name,
        "category": product.category, "sub_category": product.sub_category,
        "selling_price": round(product.selling_price, 2),
        "current_stock": product.current_stock, "reorder_level": product.reorder_level,
        "safety_stock": safety_stock, "avg_daily_demand": round(d_bar, 3),
        "days_of_cover": days_of_cover, "suggested_order_qty": suggested_order,
        "status": status, "supplier_id": product.supplier_id,
        "supplier_name": product.supplier.name if product.supplier else "Default Supplier",
        "lead_time_days": lead_time, "is_active": product.is_active,
    }
    if include_cost:
        data["cost_price"] = round(product.cost_price, 2)
        margin = ((product.selling_price - product.cost_price) / product.selling_price) * 100 if product.selling_price > 0 else 0.0
        data["margin_percent"] = round(margin, 1)
    return data
