# Viva Preparation Guide — Likely Examiner Questions

1. **Why Gradient Boosting / Random Forest over Linear Regression?**
   Profit reacts non-linearly to discounts across categories (high discounts push margins negative). Tree ensembles capture those interaction terms, improving held-out R² from ~0.64 to ~0.97.
2. **How do you prevent overselling and race conditions?**
   Checkout executes in a single SQLite transaction using an atomic conditional update: `UPDATE products SET current_stock = current_stock - :q WHERE id = :pid AND current_stock >= :q`. If `rowcount != 1`, the entire transaction rolls back.
3. **How is double-clicking the checkout button handled?**
   The frontend generates a unique `Idempotency-Key` header per checkout attempt; the backend enforces a unique constraint on `invoices.idempotency_key` and returns the original invoice on duplicate retries.
4. **Is there data leakage in the ML pipeline?**
   No. Profit is never included in the features; scaling and one-hot encoding run inside a scikit-learn `Pipeline` fitted strictly on the training split; monthly forecasts use expanding-window walk-forward validation.
5. **What data is real vs. synthetic?**
   Order structure, categories, pricing, and discount-profit relationships follow the Sample Superstore retail schema; opening stock levels, 12 suppliers, lead times, and demo users are explicitly labelled synthetic.
