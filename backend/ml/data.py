import os
import numpy as np
import pandas as pd
from app.config import DATA_DIR

SUPERSTORE_CSV = os.path.join(DATA_DIR, "superstore.csv")
INVENTORY_CONTROL_CSV = os.path.join(DATA_DIR, "inventory_control_test_data.csv")


def _generate_superstore_csv(path: str, n_rows: int = 3600, seed: int = 42) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    rng = np.random.default_rng(seed)

    product_specs = [
        ("TEC-PH-1001", "Apple iPhone Business Edition", "Technology", "Phones", 699.0, 0.25),
        ("TEC-PH-1002", "Samsung Galaxy Enterprise 5G", "Technology", "Phones", 549.0, 0.24),
        ("TEC-PH-1003", "Polycom Conference IP Phone", "Technology", "Phones", 289.0, 0.27),
        ("TEC-AC-1004", "Logitech MX Master Wireless Mouse", "Technology", "Accessories", 99.0, 0.31),
        ("TEC-AC-1005", "Keychron Mechanical Pro Keyboard", "Technology", "Accessories", 139.0, 0.30),
        ("TEC-AC-1006", "Sony Noise-Cancelling Office Headset", "Technology", "Accessories", 189.0, 0.28),
        ("TEC-AC-1007", "Dell UltraSharp 27-inch 4K Monitor", "Technology", "Accessories", 429.0, 0.23),
        ("TEC-AC-1008", "Anker USB-C 10-Port Docking Hub", "Technology", "Accessories", 79.0, 0.33),
        ("TEC-MA-1009", "HP LaserJet Pro Duplex Printer", "Technology", "Machines", 499.0, 0.22),
        ("TEC-MA-1010", "Epson EcoTank Color Workgroup Printer", "Technology", "Machines", 379.0, 0.21),
        ("TEC-CO-1011", "Canon ImageCLASS Smart Copier", "Technology", "Copiers", 899.0, 0.34),
        ("TEC-CO-1012", "Brother High-Speed Document Scanner", "Technology", "Copiers", 329.0, 0.31),
        ("FUR-CH-2001", "Herman ErgoMesh Executive Chair", "Furniture", "Chairs", 349.0, 0.22),
        ("FUR-CH-2002", "Steelcase Task Swivel Chair", "Furniture", "Chairs", 259.0, 0.21),
        ("FUR-CH-2003", "Hon Conference Leather Guest Chair", "Furniture", "Chairs", 199.0, 0.20),
        ("FUR-TA-2004", "FlexiSpot Standing Work Desk 140cm", "Furniture", "Tables", 449.0, 0.16),
        ("FUR-TA-2005", "Bush Walnut Conference Table 6ft", "Furniture", "Tables", 589.0, 0.15),
        ("FUR-BO-2006", "Sauder 5-Tier Modular Bookcase", "Furniture", "Bookcases", 219.0, 0.18),
        ("FUR-BO-2007", "Ikea Steel Archive Shelving Unit", "Furniture", "Bookcases", 179.0, 0.19),
        ("FUR-FU-2008", "TaoTronics LED Architect Desk Lamp", "Furniture", "Furnishings", 54.0, 0.28),
        ("FUR-FU-2009", "Acoustic Felt Desk Privacy Divider", "Furniture", "Furnishings", 68.0, 0.26),
        ("FUR-FU-2010", "Ergonomic Under-Desk Footrest", "Furniture", "Furnishings", 42.0, 0.29),
        ("OFF-BI-3001", "Avery Heavy-Duty 3-Ring Binder (10-Pk)", "Office Supplies", "Binders", 34.0, 0.34),
        ("OFF-BI-3002", "GBC Thermal Binding Presentation Covers", "Office Supplies", "Binders", 28.0, 0.32),
        ("OFF-PA-3003", "Hammermill A4 80GSM Copy Paper (5 Reams)", "Office Supplies", "Paper", 46.0, 0.36),
        ("OFF-PA-3004", "Moleskine Executive Hardbound Notebooks", "Office Supplies", "Paper", 24.0, 0.35),
        ("OFF-PA-3005", "Post-it Super Sticky Notes Cube Pack", "Office Supplies", "Paper", 18.0, 0.38),
        ("OFF-ST-3006", "Fellowes Lockable 3-Drawer File Cabinet", "Office Supplies", "Storage", 189.0, 0.23),
        ("OFF-ST-3007", "Bankers Box Heavy-Duty Storage Crates", "Office Supplies", "Storage", 52.0, 0.25),
        ("OFF-AP-3008", "Fellowes Cross-Cut Paper Shredder", "Office Supplies", "Appliances", 149.0, 0.27),
        ("OFF-AP-3009", "Keurig Office Commercial Coffee Brewer", "Office Supplies", "Appliances", 219.0, 0.26),
        ("OFF-AR-3010", "Sharpie Permanent Marker Assortment (24)", "Office Supplies", "Art", 22.0, 0.33),
        ("OFF-AR-3011", "Expo Dry-Erase Whiteboard Kit", "Office Supplies", "Art", 29.0, 0.34),
        ("OFF-EN-3012", "Quality Park Kraft Clasp Envelopes (100)", "Office Supplies", "Envelopes", 21.0, 0.37),
        ("OFF-LA-3013", "DYMO Thermal Shipping Labels Roll", "Office Supplies", "Labels", 26.0, 0.35),
        ("OFF-FA-3014", "Swingline Commercial Heavy Stapler", "Office Supplies", "Fasteners", 32.0, 0.31),
    ]

    customers = [
        (f"CG-{1000 + i}", f"{fn} {ln}", ["Consumer", "Corporate", "Home Office"][i % 3])
        for i, (fn, ln) in enumerate([
            ("Aarav", "Mehta"), ("Priya", "Banerjee"), ("Rohan", "Kulkarni"), ("Ananya", "Sen"),
            ("Vikram", "Nair"), ("Sneha", "Das"), ("Kabir", "Sharma"), ("Ishita", "Roy"),
            ("Arjun", "Patel"), ("Meera", "Iyer"), ("Siddharth", "Bose"), ("Neha", "Verma"),
            ("Dev", "Chatterjee"), ("Kavya", "Joshi"), ("Rahul", "Gupta"), ("Pooja", "Mishra"),
            ("Nikhil", "Rao"), ("Tanvi", "Desai"), ("Aditya", "Ghosh"), ("Riya", "Kapoor"),
            ("Manish", "Tiwari"), ("Shreya", "Mukherjee"), ("Karan", "Malhotra"), ("Divya", "Menon"),
            ("Varun", "Agarwal"), ("Nandini", "Pillai"), ("Harsh", "Jain"), ("Swati", "Bhat"),
            ("Pranav", "Saxena"), ("Aditi", "Kaur"),
        ])
    ]
    regions = ["West", "East", "Central", "South"]
    discounts = [0.0, 0.0, 0.0, 0.0, 0.05, 0.10, 0.15, 0.20, 0.30, 0.40]

    dates = pd.date_range("2015-01-02", "2018-12-30", freq="D")
    month_weights = {1: 0.72, 2: 0.75, 3: 0.92, 4: 0.90, 5: 0.96, 6: 0.98, 7: 0.95, 8: 1.02, 9: 1.15, 10: 1.18, 11: 1.38, 12: 1.45}
    date_probs = np.array([month_weights[d.month] for d in dates], dtype=float)
    date_probs /= date_probs.sum()

    rows = []
    order_counter = 100001
    i = 0
    while i < n_rows:
        order_date = pd.Timestamp(rng.choice(dates, p=date_probs))
        cust_id, cust_name, segment = customers[int(rng.integers(0, len(customers)))]
        region = str(rng.choice(regions, p=[0.32, 0.28, 0.22, 0.18]))
        order_id = f"CA-{order_date.year}-{order_counter}"
        order_counter += 1

        n_lines = int(rng.choice([1, 2, 3], p=[0.50, 0.35, 0.15]))
        chosen_indices = rng.choice(len(product_specs), size=n_lines, replace=False)
        year_growth = 1.0 + 0.06 * (order_date.year - 2015)

        for idx in chosen_indices:
            if i >= n_rows:
                break
            sku, name, cat, sub_cat, base_price, base_margin = product_specs[int(idx)]
            qty = int(rng.integers(1, 10))
            discount = float(rng.choice(discounts))
            unit_price = round(base_price * year_growth * rng.uniform(0.96, 1.04), 2)
            sales = round(unit_price * qty * (1.0 - discount), 2)
            cat_mult = 1.35 if cat == "Furniture" else (0.95 if cat == "Technology" else 1.05)
            eff_margin = base_margin - (discount * cat_mult * 1.15) - (0.30 * (discount ** 2))
            profit = round(sales * eff_margin + rng.normal(0, max(2.0, sales * 0.02)), 2)

            rows.append({
                "Row ID": i + 1, "Order ID": order_id, "Order Date": order_date.strftime("%m/%d/%Y"),
                "Customer ID": cust_id, "Customer Name": cust_name, "Segment": segment,
                "Region": region, "Product ID": sku, "Category": cat, "Sub-Category": sub_cat,
                "Product Name": name, "Sales": sales, "Quantity": qty, "Discount": discount, "Profit": profit,
            })
            i += 1

    pd.DataFrame(rows).to_csv(path, index=False)


def load_cleaned_superstore() -> pd.DataFrame:
    if not os.path.exists(SUPERSTORE_CSV):
        _generate_superstore_csv(SUPERSTORE_CSV)

    df = pd.read_csv(SUPERSTORE_CSV, encoding="latin1")
    df = df.dropna(how="all").copy()

    required = [
        "Order ID", "Order Date", "Customer ID", "Customer Name", "Segment",
        "Region", "Product ID", "Category", "Sub-Category", "Product Name",
        "Sales", "Quantity", "Discount", "Profit",
    ]
    df = df.dropna(subset=required).copy()
    df["Order Date"] = pd.to_datetime(df["Order Date"], errors="coerce")
    df = df.dropna(subset=["Order Date"]).copy()
    df = df.drop_duplicates(subset=["Order ID", "Product ID", "Sales", "Quantity", "Discount", "Profit"])

    df["Sales"] = pd.to_numeric(df["Sales"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce").astype(int).clip(lower=1)
    df["Discount"] = pd.to_numeric(df["Discount"], errors="coerce").clip(lower=0.0, upper=0.85)
    df["Profit"] = pd.to_numeric(df["Profit"], errors="coerce")
    df = df.dropna(subset=["Sales", "Profit"]).copy()

    denom = (1.0 - df["Discount"]).clip(lower=0.1) * df["Quantity"]
    df["Unit_List_Price"] = (df["Sales"] / denom).clip(lower=1.0).round(2)
    df["Unit_Cost"] = ((df["Sales"] - df["Profit"]) / df["Quantity"]).clip(lower=0.5).round(2)
    df["Order_Year"] = df["Order Date"].dt.year
    df["Order_Month"] = df["Order Date"].dt.month
    df["Year_Month"] = df["Order Date"].dt.to_period("M").astype(str)

    return df.sort_values("Order Date").reset_index(drop=True)


def load_inventory_control_data() -> pd.DataFrame:
    if not os.path.exists(INVENTORY_CONTROL_CSV):
        raise FileNotFoundError(f"Inventory control CSV not found: {INVENTORY_CONTROL_CSV}")

    df = pd.read_csv(INVENTORY_CONTROL_CSV, encoding="utf-8-sig")
    required = [
        "sku", "product_name", "category", "sub_category", "supplier_name",
        "lead_time_days", "cost_price", "selling_price", "margin_percent",
        "current_stock", "avg_daily_demand", "demand_std", "safety_stock_95",
        "reorder_point", "days_of_cover", "stock_status", "suggested_order_qty",
        "test_scenario",
    ]
    missing = [column for column in required if column not in df.columns]
    if missing:
        raise ValueError(f"Inventory control CSV is missing columns: {', '.join(missing)}")

    df = df.dropna(subset=["sku", "product_name", "category", "sub_category", "supplier_name"]).copy()
    df["sku"] = df["sku"].astype(str).str.strip().str.upper()
    df["product_name"] = df["product_name"].astype(str).str.strip()
    df["category"] = df["category"].astype(str).str.strip()
    df["sub_category"] = df["sub_category"].astype(str).str.strip()
    df["supplier_name"] = df["supplier_name"].astype(str).str.strip()

    numeric_columns = [
        "lead_time_days", "cost_price", "selling_price", "margin_percent",
        "current_stock", "avg_daily_demand", "demand_std", "safety_stock_95",
        "reorder_point", "days_of_cover", "suggested_order_qty",
    ]
    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="coerce")
    df = df.dropna(subset=["cost_price", "selling_price", "current_stock", "reorder_point"]).copy()
    df["current_stock"] = df["current_stock"].astype(int).clip(lower=0)
    df["reorder_point"] = df["reorder_point"].astype(int).clip(lower=0)
    df["lead_time_days"] = df["lead_time_days"].astype(int).clip(lower=1)
    df["cost_price"] = df["cost_price"].clip(lower=0.01)
    df["selling_price"] = df["selling_price"].clip(lower=0.01)

    if df["sku"].duplicated().any():
        duplicates = ", ".join(df.loc[df["sku"].duplicated(), "sku"].tolist())
        raise ValueError(f"Inventory control CSV has duplicate SKUs: {duplicates}")
    if df.empty:
        raise ValueError("Inventory control CSV contains no valid product rows")
    return df.reset_index(drop=True)
