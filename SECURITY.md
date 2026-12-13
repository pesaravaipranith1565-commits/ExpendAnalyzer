# Security Policy — ExpendAnalyzer

## Implemented Security Controls

1. **Password Security (`backend/app/security/password.py`):**
   - Passwords are hashed using **Argon2id** via `pwdlib`.
   - Plaintext passwords and password hashes are never logged or returned in any API response.
2. **JWT Authentication (`backend/app/security/jwt_handler.py`):**
   - Signed with **HS256** using `JWT_SECRET_KEY` from environment variables.
   - Tokens include `sub`, `iat`, `exp`, and `jti` claims with strict algorithm and expiration verification.
3. **User Data Isolation:**
   - Every transaction, category, budget, analytics query, and export is strictly scoped to `current_user["_id"]` from the verified JWT.
   - Client-supplied `user_id`, `_id`, and `_rev` fields are rejected (`ConfigDict(extra="forbid")`).
4. **Rate Limiting & HTTP Security Headers (`backend/app/main.py`, `backend/app/routers/auth.py`):**
   - Sliding-window login rate limiter (`10 attempts / 60s` per IP).
   - Security headers on all API responses: `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Cache-Control: no-store`.
5. **Secret Management:**
   - All API keys and secrets use Pydantic `SecretStr` and are excluded from Git (`.gitignore`) and Docker images (`.dockerignore`).
