# API Documentation — ExpendAnalyzer

Interactive Swagger UI is available at `/docs` (OpenAPI JSON at `/openapi.json`).

## Authentication
- `POST /auth/register` — Register a new user (`201 Created`)
- `POST /auth/login` — Authenticate and receive HS256 JWT (`200 OK`)
- `GET /auth/me` — Get authenticated user profile (`200 OK`, Bearer JWT required)

## Transactions
- `POST /transactions` — Create income or expense (`201 Created`)
- `GET /transactions` — List paginated user transactions (`200 OK`)
- `GET /transactions/summary` — Exact integer-paise summary (`200 OK`)
- `GET /transactions/{id}` — Get single transaction (`200 OK`)
- `PATCH /transactions/{id}` — Update transaction (`200 OK`)
- `DELETE /transactions/{id}` — Delete transaction (`204 No Content`)

## Categories & Budgets
- `GET /categories`, `POST /categories`, `PATCH /categories/{id}`
- `GET /budgets`, `PUT /budgets`

## ML, AI & Features
- `GET /analytics/overview` — Health score, anomalies, 3-month forecast, eco score, category breakdown, heatmap
- `GET /analytics/simulate` — What-if savings simulator
- `GET /analytics/optimize-budget` — Proportional budget optimizer
- `POST /ai/chat`, `GET /ai/recommendations`, `GET /ai/story`, `POST /ai/improvement-plan`
- `POST /features/import/csv`, `GET /features/export/csv`, `GET /features/export/pdf`
- `POST /features/receipt-ocr`, `GET /features/alerts`, `GET /features/security-alerts`, `GET /features/challenges`
