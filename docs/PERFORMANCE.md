# Performance & Optimization — ExpendAnalyzer

## Implemented Optimizations
1. **Cloudant Client & IAM Token Caching (`backend/app/database.py`):** Caches the `CloudantV1` client instance so IAM bearer tokens are reused across requests instead of re-authenticating on every call.
2. **Bulk CSV Import (`backend/app/routers/features.py`):** Uses Cloudant `post_bulk_docs` to insert all valid CSV rows in a single HTTP request.
3. **Client-Side Chart & Eco Score Fallbacks (`frontend/src/App.jsx`):** Computes category breakdowns, daily heatmaps, and Eco Score immediately from loaded transactions, and batches dashboard requests to respect IBM Cloudant Lite's 5 queries/sec limit.
4. **Single-Container Production Serving (`Dockerfile`, `backend/app/main.py`):** Serves compiled Vite static assets directly from FastAPI on the same origin.
