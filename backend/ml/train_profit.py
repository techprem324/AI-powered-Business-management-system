import os
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from app.config import ARTIFACTS_DIR, REPORTS_DIR
from ml.data import load_cleaned_superstore

PROFIT_MODEL_PATH = os.path.join(ARTIFACTS_DIR, "profit_model.joblib")
NUMERIC_FEATURES = ["Sales", "Quantity", "Discount", "Order_Month"]
CATEGORICAL_FEATURES = ["Category", "Sub-Category", "Region", "Segment"]


def _build_preprocessor() -> ColumnTransformer:
    return ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )


def _eval_models(X_train, X_test, y_train, y_test):
    candidates = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=160, max_depth=14, random_state=42, n_jobs=-1),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=180, learning_rate=0.07, max_depth=5, random_state=42),
    }
    rows, fitted, preds_map = [], {}, {}
    for name, est in candidates.items():
        pipe = Pipeline([("prep", _build_preprocessor()), ("model", est)])
        pipe.fit(X_train, y_train)
        preds = pipe.predict(X_test)
        rows.append({
            "model": name,
            "rmse": round(float(np.sqrt(mean_squared_error(y_test, preds))), 2),
            "mae": round(float(mean_absolute_error(y_test, preds)), 2),
            "r2": round(float(r2_score(y_test, preds)), 4),
        })
        fitted[name] = pipe
        preds_map[name] = preds
    return rows, fitted, preds_map


def train_profit_models() -> dict:
    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    os.makedirs(REPORTS_DIR, exist_ok=True)

    df = load_cleaned_superstore()
    X = df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    y = df["Profit"]

    max_year = int(df["Order_Year"].max())
    train_mask = df["Order_Year"] < max_year
    test_mask = df["Order_Year"] == max_year

    if train_mask.sum() < 50 or test_mask.sum() < 20:
        X_tr_t, X_te_t, y_tr_t, y_te_t = train_test_split(X, y, test_size=0.2, random_state=42)
    else:
        X_tr_t, y_tr_t = X[train_mask], y[train_mask]
        X_te_t, y_te_t = X[test_mask], y[test_mask]

    time_rows, time_fitted, time_preds = _eval_models(X_tr_t, X_te_t, y_tr_t, y_te_t)
    X_tr_r, X_te_r, y_tr_r, y_te_r = train_test_split(X, y, test_size=0.2, random_state=42)
    random_rows, _, _ = _eval_models(X_tr_r, X_te_r, y_tr_r, y_te_r)

    best_name = max(time_rows, key=lambda r: r["r2"])["model"]

    rf_pipe = time_fitted["Random Forest"]
    feat_names = rf_pipe.named_steps["prep"].get_feature_names_out()
    importances = rf_pipe.named_steps["model"].feature_importances_
    grouped = {}
    for fname, imp in zip(feat_names, importances):
        clean = fname.replace("num__", "").replace("cat__", "")
        orig = clean.split("_")[0] if clean.startswith(("Category", "Sub-Category", "Region", "Segment")) else clean
        grouped[orig] = grouped.get(orig, 0.0) + float(imp)

    feature_importances = sorted(
        [{"feature": k, "importance": round(v * 100, 2)} for k, v in grouped.items()],
        key=lambda x: x["importance"],
        reverse=True,
    )

    best_preds = time_preds[best_name]
    step = max(1, len(y_te_t) // 150)
    pred_vs_actual = [
        {"actual": round(float(a), 2), "predicted": round(float(p), 2)}
        for a, p in zip(y_te_t.values[::step], best_preds[::step])
    ][:150]

    best_estimator = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=160, max_depth=14, random_state=42, n_jobs=-1),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=180, learning_rate=0.07, max_depth=5, random_state=42),
    }[best_name]
    production_pipe = Pipeline([("prep", _build_preprocessor()), ("model", best_estimator)])
    production_pipe.fit(X, y)

    import sklearn
    joblib.dump(
        {"model_name": best_name, "model_version": f"sklearn-{sklearn.__version__}", "pipeline": production_pipe},
        PROFIT_MODEL_PATH,
    )
    _save_figures(time_rows, feature_importances, y_te_t.values, best_preds, best_name)

    return {
        "best_model": best_name,
        "model_version": f"sklearn-{sklearn.__version__}",
        "dataset_rows": int(len(df)),
        "time_split": {"train_rows": int(len(X_tr_t)), "test_rows": int(len(X_te_t)), "test_year": max_year, "models": time_rows},
        "random_split": {"train_rows": int(len(X_tr_r)), "test_rows": int(len(X_te_r)), "models": random_rows},
        "feature_importances": feature_importances,
        "predicted_vs_actual": pred_vs_actual,
    }


def _save_figures(time_rows, feature_importances, y_true, y_pred, best_name):
    fig, ax = plt.subplots(figsize=(7, 4))
    names = [r["model"] for r in time_rows]
    r2s = [r["r2"] for r in time_rows]
    ax.bar(names, r2s, color=["#94A3B8" if n != best_name else "#4F46E5" for n in names], width=0.5)
    ax.set_ylabel("Held-out R² (Time Split)")
    ax.set_title("Profit Prediction Model Comparison (Test Year 2018)")
    ax.set_ylim(0, 1.05)
    for i, v in enumerate(r2s):
        ax.text(i, v + 0.02, f"{v:.4f}", ha="center", fontsize=9, fontweight="bold")
    fig.tight_layout()
    fig.savefig(os.path.join(REPORTS_DIR, "model_comparison.png"), dpi=140)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    feats = [f["feature"] for f in feature_importances][::-1]
    imps = [f["importance"] for f in feature_importances][::-1]
    ax.barh(feats, imps, color="#4F46E5")
    ax.set_xlabel("Relative Importance (%)")
    ax.set_title("Random Forest Feature Importances")
    fig.tight_layout()
    fig.savefig(os.path.join(REPORTS_DIR, "feature_importance.png"), dpi=140)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 5))
    ax.scatter(y_true, y_pred, alpha=0.45, s=18, color="#0EA5E9")
    mn, mx = min(float(y_true.min()), float(y_pred.min())), max(float(y_true.max()), float(y_pred.max()))
    ax.plot([mn, mx], [mn, mx], "r--", linewidth=1.3, label="Ideal Fit (y = x)")
    ax.set_xlabel("Actual Profit ($)")
    ax.set_ylabel("Predicted Profit ($)")
    ax.set_title(f"Predicted vs Actual Profit ({best_name})")
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(REPORTS_DIR, "predicted_vs_actual.png"), dpi=140)
    plt.close(fig)
