# ExpendAnalyzer — AI-Powered Expense Tracking, Predictive Analytics & Financial Recommendation System

**Live Demo:** https://expendanalyzer.onrender.com

![CI](https://github.com/pesaravaipranith1565-commits/ExpendAnalyzer/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12%2B-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688)
![React](https://img.shields.io/badge/React-18-61DAFB)
![IBM Cloudant](https://img.shields.io/badge/Database-IBM%20Cloudant%20Lite-1261FE)
![IBM Granite](https://img.shields.io/badge/AI-IBM%20Granite%20(watsonx.ai)-0F62FE)

**ExpendAnalyzer** is a full-stack personal finance platform built with **FastAPI**, **React + Vite + Tailwind CSS + Recharts**, **IBM Cloudant Lite**, **Scikit-learn**, and **IBM Granite (watsonx.ai)**.

---

## Key Features

- **Sample-Data Demo Mode:** Click **Try Sample-Data Demo (No Sign-Up)** on the login screen to explore a populated dashboard, add an expense, see live budget threshold impact, and view recommendations without creating an account.
- **Authentication & Security:** Argon2id password hashing, HS256 JWT authentication, sliding-window login rate limiting, HTTP security headers, and strict per-user data isolation.
- **Exact Accounting (INR / USD):** Integer-paise internal storage, bulk CSV import (`post_bulk_docs`), CSV & PDF (ReportLab) export, and receipt OCR (Tesseract).
- **Interactive Visualizations:** Spending by Category (PieChart), Daily Spending Heatmap (BarChart), Income vs Expenses (AreaChart), and Income vs Expenses Trend (smooth LineChart).
- **Budgets & Alerts:** Monthly category/overall budgets with `Normal`, `Warning`, `Limit Reached`, and `Exceeded` thresholds, plus in-app security & anomaly notifications.
- **AI & Machine Learning:** Live IBM Granite AI Assistant, 3-month `LinearRegression` expense forecasting, `IsolationForest` anomaly detection, What-If Savings Simulator, and semi-circular Eco Score gauge.

---

## ML Evaluation Results

Evaluated via [`backend/scripts/evaluate_ml.py`](backend/scripts/evaluate_ml.py) (see [`docs/ML_EVALUATION.md`](docs/ML_EVALUATION.md)):
- **Expense Forecasting (24-month chronological split + zero-expense month):**
  - Historical Mean Baseline: `MAE = ₹6,927.78`, `RMSE = ₹7,004.97`
  - Last-Month Baseline: `MAE = ₹750.00`, `RMSE = ₹786.34`
  - `LinearRegression`: `MAE = ₹1,462.76`, `RMSE = ₹1,512.26`
- **Anomaly Detection (`IsolationForest` on 100 labeled synthetic transactions):** `Precision = 0.8667`, `Recall = 0.8667`, `F1 = 0.8667`, `FPR = 0.0235`.

---

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [ML Evaluation](docs/ML_EVALUATION.md)
- [Testing Guide](docs/TESTING.md)
- [Security Policy](SECURITY.md)
- [Implementation Status](IMPLEMENTATION_STATUS.md)

---

## Running from a Fresh Clone

### 1. Clone & Configure Environment
```bash
git clone https://github.com/pesaravaipranith1565-commits/ExpendAnalyzer.git
cd ExpendAnalyzer
```
Copy `backend/.env.example` to `backend/.env` and set `JWT_SECRET_KEY`, `IBM_CLOUDANT_URL`, `IBM_CLOUDANT_APIKEY`, and (optionally) `WATSONX_*` credentials.

### 2. Backend Setup & Start
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8001
```

### 3. Frontend Setup & Start
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173/` (or click **Try Sample-Data Demo (No Sign-Up)**).

## Single-Container Docker Deployment (Render)

```bash
docker build -t expendanalyzer .
docker run --rm -p 8080:8000 --env-file backend/.env expendanalyzer
```
