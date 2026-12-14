import argparse, os, random
from datetime import datetime
import pandas as pd
from app.config import DEFAULT_DB_PATH
from app.database import Base, SessionLocal, engine
from app.models import AppSetting, Customer, Invoice, InvoiceItem, PredictionLog, Product, StockMovement, Supplier, User
from app.security import hash_password
from app.services.ml_service import ensure_models_loaded, predict_line_profit
from ml.data import load_cleaned_superstore, load_inventory_control_data

SUPPLIERS_SEED = [
    ("Apex Technology Distribution", "Rohan Kapoor", "orders@apextech.demo", 5),
    ("Pacific Peripherals Corp", "Meera Nair", "supply@pacificperiph.demo", 4),
    ("Quantum Office Machines", "Vikram Malhotra", "dispatch@quantummach.demo", 8),
    ("ErgoLine Furniture Works", "Priya Chatterjee", "sales@ergoline.demo", 9),
    ("Nordic Workspace Interiors", "Arjun Mehta", "logistics@nordicwork.demo", 7),
    ("Metro Studio Furnishings", "Sneha Iyer", "orders@metrofurnish.demo", 6),
    ("Eastern Paper & Pulp Co.", "Debashis Sen", "supply@easternpaper.demo", 3),
    ("BindPro Stationery Supply", "Kavita Joshi", "orders@bindpro.demo", 4),
    ("SafeStore Filing Systems", "Siddharth Bose", "dispatch@safestore.demo", 6),
    ("OfficeCraft Appliances", "Neha Verma", "sales@officecraft.demo", 5),
    ("Spectrum Art & Labels", "Karan Patel", "supply@spectrumart.demo", 3),
    ("SwiftPack Envelopes Ltd.", "Ananya Roy", "orders@swiftpack.demo", 4),
]
def seed_database(reset: bool = False) -> bool:
    if reset and os.path.exists(DEFAULT_DB_PATH):
        engine.dispose()
        os.remove(DEFAULT_DB_PATH)
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        if not reset and db.query(Product).count() > 0:
            return False
        rng = random.Random(42)
        admin = User(name="Administrator", email="admin@cartiq.demo", role="admin", password_hash=hash_password("Admin@123"), is_active=True)
        cashier = User(name="Cashier", email="cashier@cartiq.demo", role="cashier", password_hash=hash_password("Cashier@123"), is_active=True)
        db.add_all([admin, cashier])
        db.flush()

        suppliers = [Supplier(name=n, contact_name=c, email=e, lead_time_days=l) for n, c, e, l in SUPPLIERS_SEED]
        db.add_all(suppliers)
        db.flush()
        supplier_by_name = {supplier.name: supplier for supplier in suppliers}

        df = load_cleaned_superstore()
        inventory_df = load_inventory_control_data()
        max_year = int(df["Order Date"].dt.year.max())
        now = datetime.utcnow()
        year_shift = max(0, now.year - max_year)
        df["Shifted_Date"] = df["Order Date"].apply(
            lambda d: d.replace(year=d.year + year_shift) if not (d.month == 2 and d.day == 29) else d.replace(year=d.year + year_shift, day=28)
        )
        df = df[df["Shifted_Date"] <= pd.Timestamp(now)].copy()

        products_by_sku = {}
        for row in inventory_df.itertuples(index=False):
            supplier = supplier_by_name.get(row.supplier_name)
            if supplier is None:
                raise ValueError(f"Supplier '{row.supplier_name}' from inventory CSV is not configured")
            p = Product(
                sku=row.sku,
                name=row.product_name,
                category=row.category,
                sub_category=row.sub_category,
                cost_price=round(float(row.cost_price), 2),
                selling_price=round(float(row.selling_price), 2),
                current_stock=int(row.current_stock),
                reorder_level=int(row.reorder_point),
                avg_daily_demand=float(row.avg_daily_demand),
                demand_std=float(row.demand_std),
                supplier_id=supplier.id,
                is_active=True,
            )
            db.add(p)
            products_by_sku[row.sku] = p
        db.flush()

        for p in products_by_sku.values():
            db.add(StockMovement(product_id=p.id, change_qty=p.current_stock, balance_after=p.current_stock, reason="initial", user_id=admin.id, note="Opening catalog stock (synthetic seed)", created_at=now))

        cust_by_code = {}
        for code, grp in df.groupby("Customer ID"):
            c = Customer(code=str(code), name=str(grp["Customer Name"].iloc[0]), segment=str(grp["Segment"].iloc[0]), loyalty_points=rng.randint(15, 450))
            db.add(c)
            cust_by_code[str(code)] = c
        db.flush()

        recent_orders = list(df.groupby("Order ID", sort=False))[-650:]
        pay_modes = ["upi", "card", "cash", "bank_transfer"]
        for o_idx, (order_id, grp) in enumerate(recent_orders):
            first = grp.iloc[0]
            cust = cust_by_code.get(str(first["Customer ID"]))
            created_dt = pd.Timestamp(first["Shifted_Date"]).to_pydatetime()
            subtotal, disc_total, tax_total, line_records = 0.0, 0.0, 0.0, []
            for _, row in grp.iterrows():
                prod = products_by_sku[str(row["Product ID"])]
                qty, disc_frac = int(row["Quantity"]), float(row["Discount"])
                unit_p, unit_c = float(row["Unit_List_Price"]), float(row["Unit_Cost"])
                gross, net = round(unit_p * qty, 2), round(float(row["Sales"]), 2)
                disc_amt = round(max(0.0, gross - net), 2)
                t_rate = 0.05 if prod.category == "Office Supplies" else (0.10 if prod.category == "Technology" else 0.08)
                t_amt = round(net * t_rate, 2)
                subtotal += gross; disc_total += disc_amt; tax_total += t_amt
                line_records.append((prod, qty, unit_p, unit_c, round(disc_frac * 100, 1), t_rate, net, t_amt))
            inv = Invoice(
                invoice_number=str(order_id), cashier_id=admin.id if o_idx % 2 == 0 else cashier.id,
                customer_id=cust.id if cust else None, segment=str(first["Segment"]), region=str(first["Region"]),
                subtotal=round(subtotal, 2), discount=round(disc_total, 2), tax=round(tax_total, 2),
                total=round(subtotal - disc_total + tax_total, 2), payment_mode=pay_modes[o_idx % 4], created_at=created_dt,
            )
            db.add(inv)
            db.flush()
            for prod, qty, unit_p, unit_c, disc_pct, t_rate, net, t_amt in line_records:
                db.add(InvoiceItem(invoice_id=inv.id, product_id=prod.id, product_name=prod.name, sku=prod.sku, category=prod.category, quantity=qty, unit_price=unit_p, unit_cost=unit_c, discount_percent=disc_pct, tax_rate=t_rate, line_total=net, tax_amount=t_amt))

        db.flush()
        ensure_models_loaded()
        for item in db.query(InvoiceItem).join(Invoice).order_by(Invoice.created_at.desc()).limit(12).all():
            prod = db.query(Product).filter(Product.id == item.product_id).first()
            inv = db.query(Invoice).filter(Invoice.id == item.invoice_id).first()
            if prod and inv:
                pred_val, m_name, m_ver = predict_line_profit(item.line_total, item.quantity, item.discount_percent/100.0, prod.category, prod.sub_category, inv.region, inv.segment, inv.created_at.month)
                db.add(PredictionLog(kind="sale_line", product_id=prod.id, invoice_item_id=item.id, period=inv.created_at.strftime("%Y-%m"), predicted_value=pred_val, actual_value=round(item.line_total - item.unit_cost*item.quantity, 2), model_name=m_name, model_version=m_ver, created_at=inv.created_at))

        db.add_all([AppSetting(key="currency", value="USD"), AppSetting(key="seeded_at", value=now.isoformat())])
        db.commit()
        return True
    finally:
        db.close()


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--reset", action="store_true")
    args = p.parse_args()
    print("Database seeded." if seed_database(reset=args.reset) else "Database already seeded.")
