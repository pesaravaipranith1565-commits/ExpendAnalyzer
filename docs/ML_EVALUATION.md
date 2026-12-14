# Machine Learning Evaluation — ExpendAnalyzer

Reproducible evaluation script: [`backend/scripts/evaluate_ml.py`](../backend/scripts/evaluate_ml.py)

## 1. Expense Forecasting (24-Month Holdout & Rolling Backtest)
- **Dataset:** 24 months of varied synthetic monthly expenses, including a zero-expense month (`0.0`) at month 10.
- **6-Month Chronological Holdout (18 train / 6 test):**
  | Model | MAE (INR) | RMSE (INR) |
  |---|---:|---:|
  | Historical Mean Baseline | ₹6,927.78 | ₹7,004.97 |
  | Last-Month (Naive Persistence) Baseline | **₹750.00** | **₹786.34** |
  | Scikit-learn `LinearRegression` | ₹1,462.76 | ₹1,512.26 |

- **Expanding-Window 1-Step-Ahead Rolling Backtest (`t = 6..23`):**
  | Model | Rolling MAE (INR) |
  |---|---:|
  | Historical Mean Baseline | ₹5,376.80 |
  | Last-Month (Naive Persistence) Baseline | **₹2,627.78** |
  | Scikit-learn `LinearRegression` | ₹2,729.64 |

- **Production Decision:** Because the **Last-Month Baseline** outperformed `LinearRegression` in both the 6-month holdout and the 18-step expanding-window rolling backtest, `forecast_expenses()` in [`backend/app/services/ml_service.py`](../backend/app/services/ml_service.py) was updated to use **Last-Month Baseline** as the default forecasting method.

## 2. Anomaly Detection (`IsolationForest`)
- **Dataset:** 100 labeled synthetic transactions (85 normal ~N(450, 120), 15 high-value outliers ~U(2200, 5500)).
- **Results:**
  - **Precision:** `0.8667`
  - **Recall:** `0.8667`
  - **F1-Score:** `0.8667`
  - **False Positive Rate:** `0.0235`
