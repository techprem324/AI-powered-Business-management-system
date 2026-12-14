from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session, joinedload
from app.database import get_db
from app.models import PredictionLog, User
from app.schemas import ProfitPredictRequest
from app.security import require_admin
from app.services.ml_service import ensure_models_loaded, get_ml_metrics, predict_line_profit

router = APIRouter(prefix="/api/ml", tags=["AI Insights"])

@router.get("/overview")
def ml_overview(_admin: User = Depends(require_admin)):
    m = get_ml_metrics()
    return {"generated_at": m.get("generated_at"), "profit": m["profit"]}

@router.get("/forecast")
def ml_forecast(_admin: User = Depends(require_admin)):
    return get_ml_metrics()["forecast"]

@router.post("/predict-profit")
def predict_what_if(payload: ProfitPredictRequest, db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    disc_frac = payload.discount_percent / 100.0
    gross = round(payload.unit_price * payload.quantity, 2)
    net_sales = round(gross * (1.0 - disc_frac), 2)
    pred_profit, model_name, model_ver = predict_line_profit(net_sales, payload.quantity, disc_frac, payload.category, payload.sub_category, payload.region, payload.segment, payload.order_month)
    margin_pct = round((pred_profit / net_sales) * 100, 1) if net_sales > 0 else 0.0
    advisory = (
        "Projected loss: discount exceeds sustainable margin. Lower discount below 15%."
        if pred_profit < 0
        else ("Thin margin: profitable but exposed to returns." if margin_pct < 10 else "Healthy profit margin: pricing and discount tier are well-balanced.")
    )
    log = PredictionLog(kind="what_if", product_id=payload.product_id, period=f"WhatIf-M{payload.order_month:02d}", predicted_value=pred_profit, actual_value=None, model_name=model_name, model_version=model_ver, created_at=datetime.utcnow())
    db.add(log); db.commit(); db.refresh(log)
    return {"gross_sales": gross, "net_sales": net_sales, "predicted_profit": pred_profit, "predicted_margin_percent": margin_pct, "model_name": model_name, "advisory": advisory, "log_id": log.id}

@router.get("/predictions-log")
def predictions_log(db: Session = Depends(get_db), _admin: User = Depends(require_admin)):
    logs = db.query(PredictionLog).options(joinedload(PredictionLog.product)).order_by(PredictionLog.created_at.desc(), PredictionLog.id.desc()).limit(40).all()
    return {"items": [{"id": l.id, "kind": l.kind, "product_name": l.product.name if l.product else "Custom What-If", "sku": l.product.sku if l.product else "-", "period": l.period, "predicted_value": round(l.predicted_value, 2), "actual_value": round(l.actual_value, 2) if l.actual_value is not None else None, "error": round(l.predicted_value - l.actual_value, 2) if l.actual_value is not None else None, "model_name": l.model_name, "created_at": l.created_at} for l in logs]}

@router.post("/retrain")
def retrain_models(_admin: User = Depends(require_admin)):
    m = ensure_models_loaded(force_retrain=True)
    return {"status": "retrained", "best_model": m["profit"]["best_model"], "generated_at": m["generated_at"]}
