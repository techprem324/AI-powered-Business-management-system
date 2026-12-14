import os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error
from app.config import REPORTS_DIR
from ml.data import load_cleaned_superstore


def train_monthly_forecast() -> dict:
    os.makedirs(REPORTS_DIR, exist_ok=True)
    df = load_cleaned_superstore()

    monthly = (
        df.groupby("Year_Month", as_index=False)
        .agg(total_sales=("Sales", "sum"), total_profit=("Profit", "sum"), orders=("Order ID", "nunique"))
        .sort_values("Year_Month")
        .reset_index(drop=True)
    )
    dt = pd.to_datetime(monthly["Year_Month"] + "-01")
    monthly["month"] = dt.dt.month
    monthly["month_sin"] = np.sin(2 * np.pi * monthly["month"] / 12.0)
    monthly["month_cos"] = np.cos(2 * np.pi * monthly["month"] / 12.0)
    monthly["lag_1"] = monthly["total_profit"].shift(1)
    monthly["lag_2"] = monthly["total_profit"].shift(2)
    monthly["lag_3"] = monthly["total_profit"].shift(3)
    monthly["lag_12"] = monthly["total_profit"].shift(12)
    monthly["sales_lag_1"] = monthly["total_sales"].shift(1)

    feature_cols = ["lag_1", "lag_2", "lag_3", "lag_12", "sales_lag_1", "month_sin", "month_cos"]
    model_df = monthly.dropna(subset=feature_cols).reset_index(drop=True)

    eval_horizon = min(12, max(4, len(model_df) // 3))
    start_idx = len(model_df) - eval_horizon

    actuals, naive_last_preds, seasonal_naive_preds, eval_periods = [], [], [], []
    model_preds = {"Linear Regression": [], "Random Forest": [], "Gradient Boosting": []}

    for i in range(start_idx, len(model_df)):
        train_slice = model_df.iloc[:i]
        test_row = model_df.iloc[i : i + 1]
        actuals.append(float(test_row["total_profit"].iloc[0]))
        naive_last_preds.append(float(test_row["lag_1"].iloc[0]))
        seasonal_naive_preds.append(float(test_row["lag_12"].iloc[0]))
        eval_periods.append(str(test_row["Year_Month"].iloc[0]))

        estimators = {
            "Linear Regression": LinearRegression(),
            "Random Forest": RandomForestRegressor(n_estimators=120, max_depth=5, random_state=42),
            "Gradient Boosting": GradientBoostingRegressor(n_estimators=80, max_depth=3, learning_rate=0.06, random_state=42),
        }
        for mname, est in estimators.items():
            est.fit(train_slice[feature_cols], train_slice["total_profit"])
            model_preds[mname].append(float(est.predict(test_row[feature_cols])[0]))

    def _metrics(name, preds):
        return {
            "model": name,
            "rmse": round(float(np.sqrt(mean_squared_error(actuals, preds))), 2),
            "mae": round(float(mean_absolute_error(actuals, preds)), 2),
        }

    backtest_table = [
        _metrics("Naive (Last Month)", naive_last_preds),
        _metrics("Seasonal Naive (Lag 12)", seasonal_naive_preds),
    ] + [_metrics(mname, preds) for mname, preds in model_preds.items()]

    ml_only = [r for r in backtest_table if not r["model"].startswith(("Naive", "Seasonal"))]
    best_ml = min(ml_only, key=lambda r: r["rmse"])
    naive_row = backtest_table[0]
    beats_naive = best_ml["rmse"] < naive_row["rmse"]

    best_est = {
        "Linear Regression": LinearRegression(),
        "Random Forest": RandomForestRegressor(n_estimators=120, max_depth=5, random_state=42),
        "Gradient Boosting": GradientBoostingRegressor(n_estimators=80, max_depth=3, learning_rate=0.06, random_state=42),
    }[best_ml["model"]]
    best_est.fit(model_df[feature_cols], model_df["total_profit"])

    last_dt = pd.to_datetime(monthly["Year_Month"].iloc[-1] + "-01")
    next_dt = last_dt + pd.DateOffset(months=1)
    next_period = next_dt.strftime("%Y-%m")
    next_feat = pd.DataFrame([{
        "lag_1": float(monthly["total_profit"].iloc[-1]),
        "lag_2": float(monthly["total_profit"].iloc[-2]),
        "lag_3": float(monthly["total_profit"].iloc[-3]),
        "lag_12": float(monthly["total_profit"].iloc[-12]),
        "sales_lag_1": float(monthly["total_sales"].iloc[-1]),
        "month_sin": float(np.sin(2 * np.pi * next_dt.month / 12.0)),
        "month_cos": float(np.cos(2 * np.pi * next_dt.month / 12.0)),
    }])
    next_pred = round(float(best_est.predict(next_feat)[0]), 2)
    naive_next = round(float(monthly["total_profit"].iloc[-1]), 2)

    recent = monthly.tail(12)
    series = [
        {"period": str(row["Year_Month"]), "actual_profit": round(float(row["total_profit"]), 2), "forecast_profit": None, "naive_baseline": None}
        for _, row in recent.iterrows()
    ]
    if series:
        series[-1]["forecast_profit"] = series[-1]["actual_profit"]
        series[-1]["naive_baseline"] = series[-1]["actual_profit"]
    series.append({"period": f"{next_period} (Est)", "actual_profit": None, "forecast_profit": next_pred, "naive_baseline": naive_next})

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(eval_periods, actuals, marker="o", label="Actual Profit", color="#0F172A", linewidth=2)
    ax.plot(eval_periods, model_preds[best_ml["model"]], marker="s", linestyle="--", label=f"ML ({best_ml['model']})", color="#4F46E5", linewidth=2)
    ax.plot(eval_periods, naive_last_preds, linestyle=":", label="Naive (Last Month)", color="#F59E0B", linewidth=1.8)
    ax.set_title("Walk-Forward Monthly Profit Forecast vs Naive Baseline (2018)")
    ax.set_ylabel("Monthly Profit ($)")
    ax.tick_params(axis="x", rotation=45)
    ax.legend()
    fig.tight_layout()
    fig.savefig(os.path.join(REPORTS_DIR, "monthly_forecast.png"), dpi=140)
    plt.close(fig)

    return {
        "best_forecast_model": best_ml["model"],
        "next_period": next_period,
        "next_month_predicted_profit": next_pred,
        "naive_baseline_profit": naive_next,
        "beats_naive": beats_naive,
        "honest_note": (
            f"{best_ml['model']} beats the naive last-month baseline on 12-month walk-forward RMSE "
            f"(${best_ml['rmse']:,.2f} vs ${naive_row['rmse']:,.2f})."
            if beats_naive
            else f"Naive last-month baseline (${naive_row['rmse']:,.2f}) currently outperforms {best_ml['model']} (${best_ml['rmse']:,.2f}) on 12-month walk-forward RMSE — reported honestly."
        ),
        "backtest_table": backtest_table,
        "monthly_series": series,
    }
