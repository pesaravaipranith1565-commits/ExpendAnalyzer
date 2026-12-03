# ExpendAnalyzer — AI-Powered Expense Tracking, Predictive Analytics & Financial Recommendation System

## Overview

**ExpendAnalyzer** is a full-stack academic and portfolio web application built with **FastAPI**, **React + Vite + Tailwind CSS**, **IBM Cloudant Lite**, **Scikit-learn**, and **IBM Granite (watsonx.ai)** with a local rule-based fallback.

---

## Architecture

```text
ExpendAnalyzer/
├── .github/workflows/ci.yml   # GitHub Actions CI (Pytest + Vite build)
├── backend/
│   ├── app/
│   │   ├── ai/                # IBM Granite / watsonx.ai integration
│   │   ├── ml/                # Scikit-learn analytics package
│   │   ├── repositories/      # Cloudant data access (transactions, budgets, categories)
│   │   ├── routers/           # FastAPI route handlers (auth, transactions, budgets, analytics, ai, features)
│   │   ├── schemas/           # Pydantic validation models
│   │   ├── security/          # Argon2id password hashing & JWT Bearer auth
│   │   ├── services/          # Business logic, ML, OCR, and PDF/CSV reports
│   │   ├── config.py          # Pydantic Settings (.env loader)
│   │   ├── database.py        # IBM Cloudant Lite client factory
│   │   ├── logging_config.py  # Structured logging (no secret/PII leakage)
│   │   └── main.py            # FastAPI app, CORS, centralized exception handling
│   ├── scripts/               # Cloudant smoke-test script
│   ├── tests/                 # Pytest unit & API test suite
│   ├── .env.example           # Environment template
│   └── requirements.txt       # Pinned Python dependencies
├── frontend/
│   ├── src/
│   │   ├── api.js             # Axios client with JWT interceptor
│   │   ├── App.jsx            # React dashboard, transactions, budgets, AI & ML views
│   │   └── main.jsx
│   ├── .env.example
│   └── package.json
├── docs/
│   └── implementation-plan.md
├── .gitignore
└── README.md
```

---

## Environment Configuration

1. Copy `backend/.env.example` to `backend/.env` and set:
   - `JWT_SECRET_KEY` (a strong random secret)
   - `IBM_CLOUDANT_URL`, `IBM_CLOUDANT_APIKEY`, `IBM_CLOUDANT_DB=expendanalyzer`
   - Optional for live IBM Granite: `WATSONX_API_KEY`, `WATSONX_PROJECT_ID`, `WATSONX_URL`, `GRANITE_MODEL_ID`
2. Copy `frontend/.env.example` to `frontend/.env` (defaults to `VITE_API_BASE_URL=http://127.0.0.1:8000`).

---

## Running on Windows (PowerShell)

### 1. Backend
```powershell
cd D:\ExpendAnalyzer\backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```
- API Docs: `http://127.0.0.1:8000/docs`
- Health Check: `http://127.0.0.1:8000/health`

### 2. Frontend
```powershell
cd D:\ExpendAnalyzer\frontend
npm run dev
```
- App URL: `http://localhost:5173`

### 3. Run Tests & Build
```powershell
# Backend tests
cd D:\ExpendAnalyzer\backend
.\.venv\Scripts\python.exe -m pytest -v

# Frontend production build
cd D:\ExpendAnalyzer\frontend
npm run build
```
