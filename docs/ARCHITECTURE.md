# System Architecture — ExpendAnalyzer

```text
Browser (React + Vite + Tailwind + Recharts)
        │
        ▼  Same-Origin HTTPS (Render Single Container)
FastAPI Backend (Python 3.12 + Uvicorn)
  ├── /auth/*         ──► Argon2id + HS256 JWT
  ├── /transactions/* ──► Exact Integer-Paise Accounting
  ├── /budgets/*      ──► Monthly Caps & Threshold Alerts
  ├── /analytics/*    ──► Scikit-learn (IsolationForest, LinearRegression)
  ├── /ai/*           ──► IBM Granite (watsonx.ai Runtime)
  └── /features/*     ──► Bulk CSV Import, PDF/CSV Export, Tesseract OCR
        │
        ▼  IAM API Key Auth
IBM Cloudant Lite (expendanalyzer database, Mango indexes)
```
