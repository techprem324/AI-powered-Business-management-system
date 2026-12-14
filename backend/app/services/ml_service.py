import json, os, warnings
import joblib
import pandas as pd
import sklearn
from ml.run_all import METRICS_PATH, run_all_training
from ml.train_profit import PROFIT_MODEL_PATH

_bundle = None
_metrics = None


def ensure_models_loaded(force_retrain: bool = False) -> dict:
    global _bundle, _metrics
    needs_train = force_retrain or not (os.path.exists(PROFIT_MODEL_PATH) and os.path.exists(METRICS_PATH))
    if not needs_train:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("error")
                loaded = joblib.load(PROFIT_MODEL_PATH)
            if loaded.get("model_version") != f"sklearn-{sklearn.__version__}":
                needs_train = True
            else:
                _bundle = loaded
        except Exception:
            needs_train = True

    if needs_train:
        _metrics = run_all_training()
        _bundle = joblib.load(PROFIT_MODEL_PATH)
    else:
        with open(METRICS_PATH, "r", encoding="utf-8") as f:
            _metrics = json.load(f)
    return _metrics


def get_ml_metrics() -> dict:
    if _metrics is None:
        ensure_models_loaded()
    return _metrics


def predict_line_profit(
    sales: float, quantity: int, discount_fraction: float,
    category: str, sub_category: str, region: str = "West",
    segment: str = "Consumer", order_month: int = 12,
) -> tuple[float, str, str]:
    if _bundle is None:
        ensure_models_loaded()
    row = pd.DataFrame([{
        "Sales": float(sales), "Quantity": int(quantity), "Discount": float(discount_fraction),
        "Order_Month": int(order_month), "Category": category, "Sub-Category": sub_category,
        "Region": region, "Segment": segment,
    }])
    pred = float(_bundle["pipeline"].predict(row)[0])
    return round(pred, 2), str(_bundle["model_name"]), str(_bundle.get("model_version", "1.0"))
