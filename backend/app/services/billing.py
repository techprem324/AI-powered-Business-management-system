from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional
import uuid
from fastapi import HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session, joinedload
from app.config import CATEGORY_TAX_RATES, DEFAULT_TAX_RATE, PAYMENT_MODES
from app.models import Customer, Invoice, InvoiceItem, PredictionLog, Product, StockMovement, User
from app.schemas import InvoiceCreate
from app.services.inventory import recalculate_reorder_points
from app.services.ml_service import predict_line_profit

TWO_DP = Decimal("0.01")


def _q2(val: Decimal) -> Decimal:
    return val.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def bulk_discount_rate(quantity: int) -> Decimal:
    if quantity >= 20:
        return Decimal("0.10")
    if quantity >= 10:
        return Decimal("0.05")
    return Decimal("0.00")


def category_tax_rate(category: str) -> Decimal:
    return Decimal(str(CATEGORY_TAX_RATES.get(category, DEFAULT_TAX_RATE)))


def effective_discount_rate(quantity: int, extra_discount_percent: float) -> Decimal:
    bulk = bulk_discount_rate(quantity)
    extra = Decimal(str(extra_discount_percent)) / Decimal("100")
    return Decimal("1") - (Decimal("1") - bulk) * (Decimal("1") - extra)


def get_billing_rules() -> dict:
    return {
        "bulk_discounts": [{"min_qty": 10, "discount_percent": 5}, {"min_qty": 20, "discount_percent": 10}],
        "max_extra_discount_percent": {"cashier": 10, "admin": 20},
        "category_tax_rates": {k: int(v * 100) for k, v in CATEGORY_TAX_RATES.items()},
        "default_tax_rate": int(DEFAULT_TAX_RATE * 100),
        "payment_modes": list(PAYMENT_MODES),
        "max_qty_per_line": 999,
        "max_lines_per_invoice": 50,
    }


def serialize_invoice(invoice: Invoice, include_profit: bool = True) -> dict:
    items_out = []
    total_profit = Decimal("0.00")
    for item in invoice.items:
        line_profit = _q2(Decimal(str(item.line_total)) - (Decimal(str(item.unit_cost)) * Decimal(item.quantity)))
        total_profit += line_profit
        row = {
            "id": item.id, "product_id": item.product_id, "product_name": item.product_name,
            "sku": item.sku, "category": item.category, "quantity": item.quantity,
            "unit_price": round(item.unit_price, 2), "discount_percent": round(item.discount_percent, 2),
            "tax_rate": round(item.tax_rate * 100, 1), "line_total": round(item.line_total, 2),
            "tax_amount": round(item.tax_amount, 2),
        }
        if include_profit:
            row["unit_cost"] = round(item.unit_cost, 2)
            row["line_profit"] = float(line_profit)
        items_out.append(row)

    res = {
        "id": invoice.id, "invoice_number": invoice.invoice_number, "cashier_id": invoice.cashier_id,
        "cashier_name": invoice.cashier.name if invoice.cashier else "System",
        "customer_id": invoice.customer_id,
        "customer_name": invoice.customer.name if invoice.customer else "Walk-in Customer",
        "segment": invoice.segment, "region": invoice.region,
        "subtotal": round(invoice.subtotal, 2), "discount": round(invoice.discount, 2),
        "tax": round(invoice.tax, 2), "total": round(invoice.total, 2),
        "payment_mode": invoice.payment_mode, "created_at": invoice.created_at, "items": items_out,
    }
    if include_profit:
        res["profit"] = float(_q2(total_profit))
    return res


def create_invoice_atomic(
    db: Session, payload: InvoiceCreate, cashier: User, idempotency_key: Optional[str] = None,
) -> Invoice:
    if idempotency_key:
        existing = (
            db.query(Invoice)
            .options(joinedload(Invoice.cashier), joinedload(Invoice.customer), joinedload(Invoice.items))
            .filter(Invoice.idempotency_key == idempotency_key)
            .first()
        )
        if existing:
            return existing

    max_extra = 20.0 if cashier.role == "admin" else 10.0
    merged: dict[int, tuple[int, float]] = {}
    for line in payload.items:
        if line.extra_discount_percent > max_extra:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Extra discount {line.extra_discount_percent}% exceeds {cashier.role} limit of {max_extra:.0f}%.",
            )
        if line.product_id in merged:
            prev_q, prev_d = merged[line.product_id]
            new_q = prev_q + line.quantity
            if new_q > 999:
                raise HTTPException(status_code=400, detail="Quantity per product cannot exceed 999.")
            merged[line.product_id] = (new_q, max(prev_d, line.extra_discount_percent))
        else:
            merged[line.product_id] = (line.quantity, line.extra_discount_percent)

    try:
        products_map: dict[int, Product] = {}
        for pid, (qty, _extra) in merged.items():
            prod = db.query(Product).filter(Product.id == pid, Product.is_active.is_(True)).first()
            if not prod:
                raise HTTPException(status_code=404, detail=f"Product ID {pid} not found or archived.")
            if prod.current_stock < qty:
                raise HTTPException(
                    status_code=400,
                    detail=f"Insufficient stock for '{prod.name}': requested {qty}, only {prod.current_stock} left.",
                )
            products_map[pid] = prod

        customer = None
        if payload.customer_id is not None:
            customer = db.query(Customer).filter(Customer.id == payload.customer_id).first()
            if not customer:
                raise HTTPException(status_code=404, detail="Selected customer not found.")

        now = datetime.utcnow()
        inv_number = f"BP-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
        subtotal_d, discount_d, tax_d = Decimal("0.00"), Decimal("0.00"), Decimal("0.00")
        prepared = []

        for pid, (qty, extra_pct) in merged.items():
            prod = products_map[pid]
            unit_p, unit_c = Decimal(str(prod.selling_price)), Decimal(str(prod.cost_price))
            gross = _q2(unit_p * Decimal(qty))
            eff_disc = effective_discount_rate(qty, extra_pct)
            disc_amt = _q2(gross * eff_disc)
            net_line = _q2(gross - disc_amt)
            t_rate = category_tax_rate(prod.category)
            t_amt = _q2(net_line * t_rate)
            subtotal_d += gross
            discount_d += disc_amt
            tax_d += t_amt
            prepared.append((prod, qty, unit_p, unit_c, eff_disc, t_rate, net_line, t_amt))

        grand_total_d = _q2(subtotal_d - discount_d + tax_d)
        invoice = Invoice(
            invoice_number=inv_number, idempotency_key=idempotency_key,
            cashier_id=cashier.id, customer_id=customer.id if customer else None,
            segment=customer.segment if customer else payload.segment,
            region=payload.region, subtotal=float(_q2(subtotal_d)),
            discount=float(_q2(discount_d)), tax=float(_q2(tax_d)),
            total=float(grand_total_d), payment_mode=payload.payment_mode, created_at=now,
        )
        db.add(invoice)
        db.flush()

        sold_pids, created_items = [], []
        for prod, qty, unit_p, unit_c, eff_disc, t_rate, net_line, t_amt in prepared:
            res = db.execute(
                text("UPDATE products SET current_stock = current_stock - :q WHERE id = :pid AND current_stock >= :q"),
                {"q": qty, "pid": prod.id},
            )
            if res.rowcount != 1:
                raise HTTPException(status_code=400, detail=f"Concurrent stock conflict for '{prod.name}'. Rolled back.")
            db.expire(prod, ["current_stock"])
            new_balance = prod.current_stock

            inv_item = InvoiceItem(
                invoice_id=invoice.id, product_id=prod.id, product_name=prod.name, sku=prod.sku,
                category=prod.category, quantity=qty, unit_price=float(unit_p), unit_cost=float(unit_c),
                discount_percent=float(_q2(eff_disc * Decimal("100"))), tax_rate=float(t_rate),
                line_total=float(net_line), tax_amount=float(t_amt),
            )
            db.add(inv_item)
            db.flush()
            created_items.append((inv_item, prod, float(eff_disc), float(net_line), float(unit_c) * qty))

            db.add(StockMovement(
                product_id=prod.id, change_qty=-qty, balance_after=new_balance, reason="sale",
                invoice_id=invoice.id, user_id=cashier.id, note=f"POS Sale {inv_number}", created_at=now,
            ))
            sold_pids.append(prod.id)

        if customer:
            customer.loyalty_points += max(1, int(float(grand_total_d) // 10))

        recalculate_reorder_points(db, sold_pids)

        period_str = now.strftime("%Y-%m")
        for inv_item, prod, eff_disc_f, net_line_f, line_cost_f in created_items:
            pred_val, m_name, m_ver = predict_line_profit(
                sales=net_line_f, quantity=inv_item.quantity, discount_fraction=eff_disc_f,
                category=prod.category, sub_category=prod.sub_category,
                region=invoice.region, segment=invoice.segment, order_month=now.month,
            )
            db.add(PredictionLog(
                kind="sale_line", product_id=prod.id, invoice_item_id=inv_item.id, period=period_str,
                predicted_value=pred_val, actual_value=round(net_line_f - line_cost_f, 2),
                model_name=m_name, model_version=m_ver, created_at=now,
            ))

        db.commit()
        return (
            db.query(Invoice)
            .options(joinedload(Invoice.cashier), joinedload(Invoice.customer), joinedload(Invoice.items))
            .filter(Invoice.id == invoice.id)
            .first()
        )
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Transaction failed and rolled back: {exc}")
