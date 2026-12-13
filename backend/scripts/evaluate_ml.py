"""Reproducible ML evaluation script for ExpendAnalyzer.

Evaluates:
1. Expense Forecasting: LinearRegression vs. Historical Mean Baseline (chronological split) -> MAE, RMSE
2. Anomaly Detection: IsolationForest on labeled synthetic transactions -> Precision, Recall, F1, FPR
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
    # 12 months of synthetic monthly expense totals (INR) with upward trend + seasonal noise
    months = np.arange(12).reshape(-1, 1)
    expenses = np.array(
        [14200, 14800, 15100, 15900, 16300, 16800, 17400, 17900, 18500, 19100, 19600, 20300],
        dtype=float,
    )

    # Chronological 8-month train / 4-month test split (no data leakage)
    x_train, x_test = months[:8], months[8:]
    y_train, y_test = expenses[:8], expenses[8:]

    # Baseline: historical mean
    baseline_pred = np.full_like(y_test, np.mean(y_train))
    baseline_mae = float(mean_absolute_error(y_test, baseline_pred))
    baseline_rmse = float(np.sqrt(mean_squared_error(y_test, baseline_pred)))

    # Model: LinearRegression
    model = LinearRegression().fit(x_train, y_train)
    lr_pred = model.predict(x_test)
    lr_mae = float(mean_absolute_error(y_test, lr_pred))
    lr_rmse = float(np.sqrt(mean_squared_error(y_test, lr_pred)))

    return {
        "baseline_mae": round(baseline_mae, 2),
        "baseline_rmse": round(baseline_rmse, 2),
        "lr_mae": round(lr_mae, 2),
        "lr_rmse": round(lr_rmse, 2),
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
