# Technical Interview Preparation — ExpendAnalyzer

## 30-Second Pitch
> "ExpendAnalyzer is a full-stack personal finance and predictive analytics platform built with FastAPI, React, Tailwind CSS, Recharts, IBM Cloudant Lite, Scikit-learn, and IBM Granite (watsonx.ai). It uses Argon2id and HS256 JWTs for authentication, stores money in integer paise to avoid floating-point errors, and runs in a single Docker container on Render."

## Key Engineering Trade-Offs & Bugs Solved
1. **Integer Paise vs. Floats (`backend/app/schemas/transaction.py`):** All monetary amounts are parsed via `Decimal` and stored as integer paise (`amount_minor`), eliminating floating-point drift (e.g., `0.10 + 0.20 = 0.30`).
2. **Atomic Email Uniqueness in NoSQL (`backend/app/services/auth_service.py`):** Cloudant has no SQL `UNIQUE` constraint, so registration atomically inserts an `email_index:<sha256>` document first; concurrent duplicates fail with HTTP `409 Conflict`.
3. **Cloudant Lite Rate Limits (`backend/app/database.py`, `backend/app/routers/features.py`):** Cached the `CloudantV1` client to reuse IAM tokens and switched CSV import to `post_bulk_docs` (1 request instead of N requests).
4. **Single-Container Deployment (`Dockerfile`, `backend/app/main.py`):** Multi-stage Docker build compiles `frontend/dist` and serves it from FastAPI with SPA fallback, eliminating cross-origin issues in production.
