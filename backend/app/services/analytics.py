from datetime import datetime, timedelta
from sqlalchemy.orm import Session, joinedload
from app.models import Invoice, Product, User
from app.services.billing import serialize_invoice
from app.services.inventory import get_demand_stats_map, serialize_inventory_item
from app.services.ml_service import get_ml_metrics

RANGE_DAYS = {"7d": 7, "30d": 30, "90d": 90, "365d": 365, "all": None}


def _calc_invoice_profit(inv: Invoice) -> float:
    return sum(it.line_total - (it.unit_cost * it.quantity) for it in inv.items)


def _pct_delta(current: float, previous: float) -> float:
    if previous == 0:
        return 100.0 if current > 0 else 0.0
    return round(((current - previous) / abs(previous)) * 100, 1)


def get_admin_dashboard(db: Session, range_key: str = "30d") -> dict:
    days = RANGE_DAYS.get(range_key, 30)
    now = datetime.utcnow()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)

    all_invoices = (
        db.query(Invoice)
        .options(joinedload(Invoice.cashier), joinedload(Invoice.customer), joinedload(Invoice.items))
        .order_by(Invoice.created_at.desc())
        .all()
    )
    if days is not None:
        cutoff = now - timedelta(days=days)
        prev_cutoff = cutoff - timedelta(days=days)
        curr_invs = [i for i in all_invoices if i.created_at >= cutoff]
        prev_invs = [i for i in all_invoices if prev_cutoff <= i.created_at < cutoff]
    else:
        curr_invs, prev_invs = all_invoices, []

    today_invs = [i for i in all_invoices if i.created_at >= today_start]
    rev = sum(i.total for i in curr_invs)
    prof = sum(_calc_invoice_profit(i) for i in curr_invs)
    orders = len(curr_invs)
    prev_rev = sum(i.total for i in prev_invs)
    prev_prof = sum(_calc_invoice_profit(i) for i in prev_invs)
    prev_orders = len(prev_invs)

    bucket_fmt = "%Y-%m-%d" if (days is not None and days <= 90) else "%Y-%m"
    trend_map: dict[str, dict] = {}
    for inv in reversed(curr_invs):
        key = inv.created_at.strftime(bucket_fmt)
        t = trend_map.setdefault(key, {"period": key, "revenue": 0.0, "profit": 0.0, "orders": 0})
        t["revenue"] += inv.total
        t["profit"] += _calc_invoice_profit(inv)
        t["orders"] += 1
    trend_series = [{"period": k, "revenue": round(v["revenue"], 2), "profit": round(v["profit"], 2), "orders": v["orders"]} for k, v in sorted(trend_map.items())]

    cat_map, reg_map, prod_map = {}, {}, {}
    for inv in curr_invs:
        r = reg_map.setdefault(inv.region or "West", {"region": inv.region or "West", "revenue": 0.0, "profit": 0.0})
        r["revenue"] += inv.total
        r["profit"] += _calc_invoice_profit(inv)
        for it in inv.items:
            lp = it.line_total - (it.unit_cost * it.quantity)
            c = cat_map.setdefault(it.category, {"category": it.category, "revenue": 0.0, "profit": 0.0, "units": 0})
            c["revenue"] += it.line_total
            c["profit"] += lp
            c["units"] += it.quantity
            p = prod_map.setdefault(it.product_id, {"product_id": it.product_id, "name": it.product_name, "sku": it.sku, "category": it.category, "units": 0, "revenue": 0.0, "profit": 0.0})
            p["units"] += it.quantity
            p["revenue"] += it.line_total
            p["profit"] += lp

    category_breakdown = [{"category": k, "revenue": round(v["revenue"], 2), "profit": round(v["profit"], 2), "units": v["units"]} for k, v in sorted(cat_map.items(), key=lambda kv: kv[1]["revenue"], reverse=True)]
    region_breakdown = [{"region": k, "revenue": round(v["revenue"], 2), "profit": round(v["profit"], 2)} for k, v in sorted(reg_map.items(), key=lambda kv: kv[1]["revenue"], reverse=True)]
    top_products = sorted(prod_map.values(), key=lambda x: x["revenue"], reverse=True)[:6]
    for tp in top_products:
        tp["revenue"], tp["profit"] = round(tp["revenue"], 2), round(tp["profit"], 2)

    products = db.query(Product).options(joinedload(Product.supplier)).filter(Product.is_active.is_(True)).all()
    stats_map = get_demand_stats_map(db, [p.id for p in products])
    inv_items = [serialize_inventory_item(p, *stats_map.get(p.id, (0.0, 0.0)), include_cost=True) for p in products]
    low_items = sorted([x for x in inv_items if x["status"] in ("out", "low")], key=lambda x: (0 if x["status"] == "out" else 1, x["current_stock"] - x["reorder_level"]))
    fc = get_ml_metrics()["forecast"]

    return {
        "range": range_key,
        "kpis": {
            "revenue": round(rev, 2), "revenue_delta": _pct_delta(rev, prev_rev) if days else 0.0,
            "profit": round(prof, 2), "profit_delta": _pct_delta(prof, prev_prof) if days else 0.0,
            "margin_percent": round((prof / rev) * 100, 1) if rev > 0 else 0.0,
            "orders": orders, "orders_delta": _pct_delta(orders, prev_orders) if days else 0.0,
            "avg_order_value": round(rev / orders, 2) if orders > 0 else 0.0,
            "today_sales": round(sum(i.total for i in today_invs), 2), "today_orders": len(today_invs),
            "low_stock_count": len(low_items), "out_of_stock_count": sum(1 for x in low_items if x["status"] == "out"),
            "total_skus": len(inv_items),
        },
        "trend": trend_series, "category_breakdown": category_breakdown, "region_breakdown": region_breakdown,
        "top_products": top_products, "low_stock_alerts": low_items[:8],
        "recent_invoices": [serialize_invoice(i, include_profit=True) for i in all_invoices[:8]],
        "forecast_card": {
            "next_period": fc["next_period"], "predicted_profit": fc["next_month_predicted_profit"],
            "naive_baseline": fc["naive_baseline_profit"], "best_model": fc["best_forecast_model"],
            "beats_naive": fc["beats_naive"],
        },
    }


def get_cashier_dashboard(db: Session, cashier: User) -> dict:
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    my_invs = (
        db.query(Invoice)
        .options(joinedload(Invoice.cashier), joinedload(Invoice.customer), joinedload(Invoice.items))
        .filter(Invoice.cashier_id == cashier.id)
        .order_by(Invoice.created_at.desc())
        .all()
    )
    today_invs = [i for i in my_invs if i.created_at >= today_start]
    low_count = sum(1 for p in db.query(Product).filter(Product.is_active.is_(True)).all() if p.current_stock <= p.reorder_level)
    return {
        "cashier_name": cashier.name, "today_sales": round(sum(i.total for i in today_invs), 2),
        "today_orders": len(today_invs), "total_my_orders": len(my_invs), "low_stock_count": low_count,
        "recent_invoices": [serialize_invoice(i, include_profit=False) for i in my_invs[:10]],
    }
