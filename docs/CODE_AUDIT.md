# Code Audit — ExpendAnalyzer

## Summary of Findings & Resolutions

| Severity | Finding | Affected File(s) | Resolution |
|---|---|---|---|
| **Critical** | `CloudantV1` client instantiated per request, causing repeated IAM token round-trips and timeouts | `backend/app/database.py` | Cached default `CloudantV1` client so IAM tokens are reused across requests |
| **High** | CSV import sent sequential per-row `post_document` requests, hitting 30s timeout | `backend/app/routers/features.py` | Replaced with single-request Cloudant `post_bulk_docs` |
| **High** | `Promise.all` in frontend logged users out on any non-401 error | `frontend/src/App.jsx` | Switched to `/auth/me` check + `Promise.allSettled` batching |
| **Medium** | `numpy`/`scikit-learn`/`reportlab` missing from `requirements.txt` during Docker build | `backend/requirements.txt` | Added all runtime dependencies to `requirements.txt` |
| **Medium** | CI `pytest -v` lacked `JWT_SECRET_KEY` and `backend/` on `sys.path` | `.github/workflows/ci.yml` | Added test `JWT_SECRET_KEY` env var and `python -m pytest -v` |
