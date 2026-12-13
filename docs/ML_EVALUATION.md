# Machine Learning Evaluation — ExpendAnalyzer

Reproducible evaluation script: [`backend/scripts/evaluate_ml.py`](../backend/scripts/evaluate_ml.py)

## 1. Expense Forecasting (Chronological Split)
- **Dataset:** 12 months of synthetic monthly expense totals (8-month train / 4-month chronological test split, no data leakage).
- **Results:**
  | Model | MAE (INR) | RMSE (INR) |
  |---|---:|---:|
  | Historical Mean Baseline | ₹3,325.00 | ₹3,390.06 |
  | Scikit-learn `LinearRegression` | ₹153.57 | ₹173.35 |

## 2. Anomaly Detection (`IsolationForest`)
- **Dataset:** 100 labeled synthetic transactions (85 normal ~N(450, 120), 15 high-value outliers ~U(2200, 5500)).
- **Results:**
  - **Precision:** `0.8667`
  - **Recall:** `0.8667`
  - **F1-Score:** `0.8667`
  - **False Positive Rate:** `0.0235`
