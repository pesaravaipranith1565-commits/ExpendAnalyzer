"""Reproducible ML evaluation script for ExpendAnalyzer.

Evaluates:
1. Expense Forecasting: LinearRegression vs. Historical Mean & Last-Month (Naive) Baselines
   on a 24-month chronological split (including a zero-expense month).
2. Anomaly Detection: IsolationForest on labeled synthetic transactions -> Precision, Recall, F1, FPR.
"""

import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
from sklearn.metrics import (
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    recall_score,
)


def evaluate_forecasting() -> dict[str, float]:
    # 24 months of varied synthetic monthly expenses (INR), including a zero-expense month (index 10)
    months = np.arange(24).reshape(-1, 1)
    expenses = np.array(
        [
            12100, 13400, 12900, 14500, 15200, 14800,
            16100, 15700, 16900, 17400, 0.0, 18200,
            18900, 19500, 19100, 20400, 21000, 20800,
            21600, 22300, 21900, 23100, 23800, 24500,
        ],
        dtype=float,
    )

    # Chronological 18-month train / 6-month test split (no data leakage)
    x_train, x_test = months[:18], months[18:]
    y_train, y_test = expenses[:18], expenses[18:]

    # Baseline 1: Historical Mean
    mean_pred = np.full_like(y_test, np.mean(y_train))
    mean_mae = float(mean_absolute_error(y_test, mean_pred))
    mean_rmse = float(np.sqrt(mean_squared_error(y_test, mean_pred)))

    # Baseline 2: Last-Month (Naive Persistence: y_hat_t = y_{t-1})
    last_month_pred = np.concatenate([[y_train[-1]], y_test[:-1]])
    naive_mae = float(mean_absolute_error(y_test, last_month_pred))
    naive_rmse = float(np.sqrt(mean_squared_error(y_test, last_month_pred)))

    # Model: LinearRegression
    model = LinearRegression().fit(x_train, y_train)
    lr_pred = np.maximum(model.predict(x_test), 0.0)
    lr_mae = float(mean_absolute_error(y_test, lr_pred))
    lr_rmse = float(np.sqrt(mean_squared_error(y_test, lr_pred)))

    # Expanding-window 1-step-ahead rolling backtest (t = 6..23)
    roll_actual, roll_mean, roll_last, roll_lr = [], [], [], []
    for t in range(6, len(expenses)):
        y_hist = expenses[:t]
        x_hist = months[:t]
        roll_actual.append(expenses[t])
        roll_mean.append(float(np.mean(y_hist)))
        roll_last.append(float(y_hist[-1]))
        m = LinearRegression().fit(x_hist, y_hist)
        roll_lr.append(max(0.0, float(m.predict([[t]])[0])))

    return {
        "mean_baseline_mae": round(mean_mae, 2),
        "mean_baseline_rmse": round(mean_rmse, 2),
        "last_month_mae": round(naive_mae, 2),
        "last_month_rmse": round(naive_rmse, 2),
        "lr_mae": round(lr_mae, 2),
        "lr_rmse": round(lr_rmse, 2),
        "rolling_mean_mae": round(float(mean_absolute_error(roll_actual, roll_mean)), 2),
        "rolling_last_month_mae": round(float(mean_absolute_error(roll_actual, roll_last)), 2),
        "rolling_lr_mae": round(float(mean_absolute_error(roll_actual, roll_lr)), 2),
    }


def evaluate_anomaly_detection() -> dict[str, float]:
    rng = np.random.default_rng(42)
    normal = rng.normal(loc=450.0, scale=120.0, size=(85, 1))
    anomalies = rng.uniform(low=2200.0, high=5500.0, size=(15, 1))

    x = np.vstack([normal, anomalies])
    y_true = np.array([0] * 85 + [1] * 15)

    model = IsolationForest(contamination=0.15, random_state=42)
    raw_preds = model.fit_predict(x)
    y_pred = np.where(raw_preds == -1, 1, 0)

    tn, fp, fn, tp = confusion_matrix(y_true, y_pred).ravel()
    fpr = float(fp / (fp + tn)) if (fp + tn) > 0 else 0.0

    return {
        "precision": round(float(precision_score(y_true, y_pred)), 4),
        "recall": round(float(recall_score(y_true, y_pred)), 4),
        "f1": round(float(f1_score(y_true, y_pred)), 4),
        "fpr": round(fpr, 4),
    }


if __name__ == "__main__":
    fc = evaluate_forecasting()
    ad = evaluate_anomaly_detection()
    print("FORECASTING:", fc)
    print("ANOMALY_DETECTION:", ad)
