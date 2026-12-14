from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    email: str
    password: str


class RegisterRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=6, max_length=120)


class UserCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=6, max_length=120)
    role: str = Field(default="cashier", pattern="^(admin|cashier)$")


class UserUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=120)
    role: Optional[str] = Field(default=None, pattern="^(admin|cashier)$")
    is_active: Optional[bool] = None


class UserOut(BaseModel):
    id: int
    name: str
    email: str
    role: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class SupplierCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=140)
    contact_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=150)
    lead_time_days: int = Field(default=7, ge=1, le=90)


class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    contact_name: Optional[str] = None
    email: Optional[str] = None
    lead_time_days: Optional[int] = Field(default=None, ge=1, le=90)


class SupplierOut(BaseModel):
    id: int
    name: str
    contact_name: str
    email: str
    lead_time_days: int
    product_count: int = 0


class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=2, max_length=140)
    segment: str = Field(default="Consumer", pattern="^(Consumer|Corporate|Home Office)$")


class CustomerOut(BaseModel):
    id: int
    code: str
    name: str
    segment: str
    loyalty_points: int

    model_config = {"from_attributes": True}


class ProductCreate(BaseModel):
    sku: str = Field(..., min_length=2, max_length=60)
    name: str = Field(..., min_length=2, max_length=220)
    category: str
    sub_category: str
    cost_price: float = Field(..., gt=0)
    selling_price: float = Field(..., gt=0)
    current_stock: int = Field(default=0, ge=0)
    supplier_id: int


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    sub_category: Optional[str] = None
    cost_price: Optional[float] = Field(default=None, gt=0)
    selling_price: Optional[float] = Field(default=None, gt=0)
    supplier_id: Optional[int] = None


class InvoiceLineIn(BaseModel):
    product_id: int
    quantity: int = Field(..., ge=1, le=999)
    extra_discount_percent: float = Field(default=0.0, ge=0.0, le=20.0)


class InvoiceCreate(BaseModel):
    customer_id: Optional[int] = None
    segment: str = Field(default="Consumer", pattern="^(Consumer|Corporate|Home Office)$")
    region: str = Field(default="West", pattern="^(West|East|Central|South)$")
    payment_mode: str = Field(default="upi", pattern="^(cash|card|upi|bank_transfer)$")
    items: List[InvoiceLineIn] = Field(..., min_length=1, max_length=50)


class RestockRequest(BaseModel):
    quantity: int = Field(..., ge=1, le=100000)
    note: Optional[str] = "Restock received"


class AdjustStockRequest(BaseModel):
    delta: int = Field(..., ge=-10000, le=10000)
    note: str = Field(..., min_length=2, max_length=200)


class ProfitPredictRequest(BaseModel):
    product_id: Optional[int] = None
    category: str = "Technology"
    sub_category: str = "Phones"
    unit_price: float = Field(..., gt=0)
    quantity: int = Field(..., ge=1, le=999)
    discount_percent: float = Field(default=0.0, ge=0.0, le=80.0)
    region: str = "West"
    segment: str = "Consumer"
    order_month: int = Field(default=12, ge=1, le=12)
