from datetime import datetime
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    role = Column(String(20), nullable=False, default="cashier")
    password_hash = Column(String(255), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    invoices = relationship("Invoice", back_populates="cashier")
    stock_movements = relationship("StockMovement", back_populates="user")


class Supplier(Base):
    __tablename__ = "suppliers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(140), unique=True, nullable=False)
    contact_name = Column(String(120), nullable=False)
    email = Column(String(150), nullable=False)
    lead_time_days = Column(Integer, nullable=False, default=7)

    products = relationship("Product", back_populates="supplier")


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    sku = Column(String(60), unique=True, nullable=False, index=True)
    name = Column(String(220), nullable=False, index=True)
    category = Column(String(80), nullable=False, index=True)
    sub_category = Column(String(80), nullable=False, index=True)
    cost_price = Column(Float, nullable=False)
    selling_price = Column(Float, nullable=False)
    current_stock = Column(Integer, nullable=False, default=0)
    reorder_level = Column(Integer, nullable=False, default=5)
    avg_daily_demand = Column(Float, nullable=True)
    demand_std = Column(Float, nullable=True)
    supplier_id = Column(Integer, ForeignKey("suppliers.id"), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True, index=True)

    supplier = relationship("Supplier", back_populates="products")
    invoice_items = relationship("InvoiceItem", back_populates="product")
    stock_movements = relationship("StockMovement", back_populates="product")
    predictions = relationship("PredictionLog", back_populates="product")


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(40), unique=True, nullable=False, index=True)
    name = Column(String(140), nullable=False, index=True)
    segment = Column(String(40), nullable=False, default="Consumer")
    loyalty_points = Column(Integer, nullable=False, default=0)

    invoices = relationship("Invoice", back_populates="customer")


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)
    idempotency_key = Column(String(120), unique=True, nullable=True, index=True)
    cashier_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    segment = Column(String(40), nullable=False, default="Consumer")
    region = Column(String(40), nullable=False, default="West")
    subtotal = Column(Float, nullable=False)
    discount = Column(Float, nullable=False, default=0.0)
    tax = Column(Float, nullable=False, default=0.0)
    total = Column(Float, nullable=False)
    payment_mode = Column(String(30), nullable=False, default="upi")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    cashier = relationship("User", back_populates="invoices")
    customer = relationship("Customer", back_populates="invoices")
    items = relationship("InvoiceItem", back_populates="invoice", cascade="all, delete-orphan")
    stock_movements = relationship("StockMovement", back_populates="invoice")


class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=False, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    product_name = Column(String(220), nullable=False)
    sku = Column(String(60), nullable=False)
    category = Column(String(80), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    unit_cost = Column(Float, nullable=False)
    discount_percent = Column(Float, nullable=False, default=0.0)
    tax_rate = Column(Float, nullable=False, default=0.08)
    line_total = Column(Float, nullable=False)
    tax_amount = Column(Float, nullable=False, default=0.0)

    invoice = relationship("Invoice", back_populates="items")
    product = relationship("Product", back_populates="invoice_items")


class StockMovement(Base):
    __tablename__ = "stock_movements"

    id = Column(Integer, primary_key=True, index=True)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False, index=True)
    change_qty = Column(Integer, nullable=False)
    balance_after = Column(Integer, nullable=False)
    reason = Column(String(30), nullable=False, index=True)
    invoice_id = Column(Integer, ForeignKey("invoices.id"), nullable=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    product = relationship("Product", back_populates="stock_movements")
    invoice = relationship("Invoice", back_populates="stock_movements")
    user = relationship("User", back_populates="stock_movements")


class PredictionLog(Base):
    __tablename__ = "predictions_log"

    id = Column(Integer, primary_key=True, index=True)
    kind = Column(String(30), nullable=False, default="sale_line")
    product_id = Column(Integer, ForeignKey("products.id"), nullable=True)
    invoice_item_id = Column(Integer, ForeignKey("invoice_items.id"), nullable=True)
    period = Column(String(30), nullable=False)
    predicted_value = Column(Float, nullable=False)
    actual_value = Column(Float, nullable=True)
    model_name = Column(String(80), nullable=False)
    model_version = Column(String(40), nullable=False, default="1.0")
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    product = relationship("Product", back_populates="predictions")


class AppSetting(Base):
    __tablename__ = "app_settings"

    key = Column(String(80), primary_key=True)
    value = Column(Text, nullable=False)
