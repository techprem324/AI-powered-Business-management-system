import os

APP_NAME = os.getenv("APP_NAME", "CartIQ")
APP_VERSION = "2.0.0"

BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
REPORTS_DIR = os.path.join(PROJECT_ROOT, "reports")
ARTIFACTS_DIR = os.path.join(BACKEND_DIR, "ml", "artifacts")

DEFAULT_DB_PATH = os.path.join(BACKEND_DIR, "cartiq.db")
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{DEFAULT_DB_PATH}")

JWT_SECRET = os.getenv("JWT_SECRET", "cartiq-local-secret-key-2026")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "720"))

CATEGORY_TAX_RATES = {
    "Office Supplies": 0.05,
    "Furniture": 0.08,
    "Technology": 0.10,
}
DEFAULT_TAX_RATE = 0.08
PAYMENT_MODES = ("cash", "card", "upi", "bank_transfer")
SEGMENTS = ("Consumer", "Corporate", "Home Office")
REGIONS = ("West", "East", "Central", "South")
