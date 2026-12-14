import json
import os
from datetime import datetime, timezone
from app.config import ARTIFACTS_DIR
from ml.train_forecast import train_monthly_forecast
from ml.train_profit import train_profit_models

METRICS_PATH = os.path.join(ARTIFACTS_DIR, "metrics.json")


def run_all_training() -> dict:
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    profit_res = train_profit_models()
    forecast_res = train_monthly_forecast()
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "profit": profit_res,
        "forecast": forecast_res,
    }
    with open(METRICS_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    return payload


if __name__ == "__main__":
    res = run_all_training()
    print("Best Profit Model:", res["profit"]["best_model"])
    print("Forecast:", res["forecast"]["honest_note"])
