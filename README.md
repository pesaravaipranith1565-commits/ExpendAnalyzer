# ExpendAnalyzer — AI-Powered Expense Tracking, Predictive Analytics & Financial Recommendation System

![CI](https://github.com/pesaravaipranith1565-commits/ExpendAnalyzer/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688)
![React](https://img.shields.io/badge/React-18-61DAFB)
![IBM Cloudant](https://img.shields.io/badge/Database-IBM%20Cloudant%20Lite-1261FE)
![IBM Granite](https://img.shields.io/badge/AI-IBM%20Granite%20(watsonx.ai)-0F62FE)

**ExpendAnalyzer** is a full-stack personal finance platform built with **FastAPI**, **React + Vite + Tailwind CSS + Recharts**, **IBM Cloudant Lite**, **Scikit-learn**, and **IBM Granite (watsonx.ai)**.

---

## Implemented Features (17 Core & AI/ML Features)

1. **Secure Authentication:** Argon2id password hashing, HS256 JWT tokens, login rate limiting, and per-user data isolation.
2. **Exact Accounting (INR / USD):** Integer-paise internal storage, income & expense CRUD, and INR/USD currency toggle.
3. **Bulk CSV Import & Export:** Single-request Cloudant `post_bulk_docs` CSV import, plus CSV & ReportLab PDF report exports.
4. **Interactive Visualizations:** Spending by Category (PieChart), Daily Spending Heatmap (BarChart), Income vs Expenses (BarChart), and smooth Income vs Expenses Trend (LineChart).
5. **Monthly Budgets & Threshold Alerts:** Category and overall budgets with `Normal`, `Warning`, `Limit Reached`, and `Exceeded` alerts.
6. **IBM Granite AI Financial Advisor:** Contextual financial recommendations via watsonx.ai (`GET /ai/recommendations`).
7. **Conversational AI Expense Assistant:** Live IBM Granite Q&A (`POST /ai/chat`) with quick prompt chips.
8. **AI Financial Storytelling:** Narrative summary of your income, expenses, and balance (`GET /ai/story`).
9. **Improve My Finances Workflow:** Integrated endpoint (`POST /ai/improvement-plan`) combining health score, anomalies, forecast, and AI advice.
10. **Predictive Expense Forecasting:** 3-month Scikit-learn `LinearRegression` forecast.
11. **Unusual Spending Detection:** Scikit-learn `IsolationForest` anomaly detection.
12. **What-If Savings Simulator:** 12-month balance and savings projection (`/analytics/simulate`).
13. **AI-Powered Budget Optimization:** Proportional category budget recommendations (`/analytics/optimize-budget`).
14. **Financial Health Score:** 0–100 wellness score based on savings rate and budget adherence.
15. **Subscription Waste Detector:** Recurring charge detection (`detect_subscriptions`).
16. **Cash Flow Risk Predictor:** Balance-based risk level (`Low` / `Medium` / `High`).
17. **Eco-Friendly Spending Analyzer & Savings Challenges:** Semi-circular Eco Score gauge, Projected Eco Score, and savings challenges, plus Receipt OCR (`pytesseract`) and Voice Expense Entry (Web Speech API).

---

## ML Evaluation Results

Evaluated via [`backend/scripts/evaluate_ml.py`](backend/scripts/evaluate_ml.py) (see [`docs/ML_EVALUATION.md`](docs/ML_EVALUATION.md)):
- **Expense Forecasting (8-mo train / 4-mo chronological test):** `LinearRegression` achieved `MAE = ₹153.57`, `RMSE = ₹173.35` vs. Historical Mean Baseline (`MAE = ₹3,325.00`, `RMSE = ₹3,390.06`).
- **Anomaly Detection (`IsolationForest` on 100 labeled synthetic transactions):** `Precision = 0.8667`, `Recall = 0.8667`, `F1 = 0.8667`, `FPR = 0.0235`.

---

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [ML Evaluation](docs/ML_EVALUATION.md)
- [Testing Guide](docs/TESTING.md)
- [Security Policy](SECURITY.md)
- [Implementation Status](IMPLEMENTATION_STATUS.md)

---

## Running Locally (Windows PowerShell)

```powershell
# Backend
cd D:\ExpendAnalyzer\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8001

# Frontend
cd D:\ExpendAnalyzer\frontend
npm run dev
```

## Single-Container Docker Deployment (Render)

```powershell
cd D:\ExpendAnalyzer
docker build -t expendanalyzer .
docker run --rm -p 8080:8000 --env-file backend\.env expendanalyzer
```
