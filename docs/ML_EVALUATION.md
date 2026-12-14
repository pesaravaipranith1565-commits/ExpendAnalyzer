# Machine Learning Evaluation — ExpendAnalyzer

Reproducible evaluation script: [`backend/scripts/evaluate_ml.py`](../backend/scripts/evaluate_ml.py)

## 1. Expense Forecasting (24-Month Chronological Split + Zero-Expense Month)
- **Dataset:** 24 months of varied synthetic monthly expenses (18-month train / 6-month chronological test split, including a zero-expense month `0.0` in the training window).
- **Results:**
  | Model | MAE (INR) | RMSE (INR) |
  |---|---:|---:|
  | Historical Mean Baseline | ₹6,927.78 | ₹7,004.97 |
  | Last-Month (Naive Persistence) Baseline | ₹750.00 | ₹786.34 |
  | Scikit-learn `LinearRegression` | ₹1,462.76 | ₹1,512.26 |

- **Observation:** `LinearRegression` outperforms the Historical Mean Baseline by ~79%, while the Last-Month Baseline is more accurate on steady month-over-month trends when a zero-expense month pulls the linear regression slope down.

## 2. Anomaly Detection (`IsolationForest`)
- **Dataset:** 100 labeled synthetic transactions (85 normal ~N(450, 120), 15 high-value outliers ~U(2200, 5500)).
- **Results:**
  - **Precision:** `0.8667`
  - **Recall:** `0.8667`
  - **F1-Score:** `0.8667`
  - **False Positive Rate:** `0.0235`
