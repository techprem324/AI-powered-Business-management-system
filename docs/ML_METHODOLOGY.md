# ML Methodology & Honest Evaluation

- **Line-Level Profit Model:** Predicts `Profit` per order line from `Sales`, `Quantity`, `Discount`, `Order_Month`, `Category`, `Sub-Category`, `Region`, and `Segment`. Evaluated primarily on a strict **time-based split** (Train ≤ 2017, Test = 2018) with preprocessing fitted inside the `sklearn.pipeline.Pipeline` on training data only (zero leakage).
- **Best Active Model:** `Gradient Boosting` (Time-split R² = `0.9691`).
- **Monthly Forecast:** Expanding-window walk-forward evaluation over 12 months comparing Linear Regression, Random Forest, and Gradient Boosting against Naive (Last Month) and Seasonal Naive (Lag 12). Random Forest beats the naive last-month baseline on 12-month walk-forward RMSE ($4,666.51 vs $6,316.99).
- **Reorder Point:** Transparent statistical formula `ROP = ceil(d_bar * L + 1.65 * sigma_d * sqrt(L))` with trailing 365-day demand (including zero-sale days) and a 3-unit floor.
