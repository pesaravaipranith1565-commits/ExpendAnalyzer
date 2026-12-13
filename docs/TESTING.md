# Testing Guide — ExpendAnalyzer

## Backend Automated Tests
Run from `D:\ExpendAnalyzer\backend`:
```powershell
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing -v
```
- Unit and API tests mock IBM Cloudant and IBM Granite so CI runs without cloud credentials.

## Frontend Production Build
Run from `D:\ExpendAnalyzer\frontend`:
```powershell
npm run build
```
