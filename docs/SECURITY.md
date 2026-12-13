# Security Architecture

1. **Authentication:** Password hashing with `pbkdf2_sha256` / `bcrypt` (via `passlib`/`bcrypt`), signed JWT access & refresh tokens (`HS256`, configurable secret via env var), email verification tokens, and password reset tokens.
2. **Authorization & Isolation:** Role-based access control (`user`, `analyst`, `admin`) and strict user-level ownership checks on all watchlists, portfolios, alerts, screeners, backtests, research notes, and uploaded files.
3. **Input Validation & Injection Prevention:** Strict Pydantic v2 schemas, SQLAlchemy parameterized queries (zero raw string SQL interpolation), and sanitized markdown/text handling.
4. **Secure File Uploads:** Chart screenshot uploads validated by MIME type, magic bytes (PNG/JPEG/WEBP), max file size (5 MB), and SHA-256 content hashing, stored outside web-executable paths.
5. **Rate Limiting & Headers:** Per-IP/user rate limiting middleware, strict CORS policy, security headers (`X-Content-Type-Options`, `X-Frame-Options`), and zero API keys in frontend code.
6. **Audit Logging:** Security-sensitive actions (register, login, failed login, password reset, portfolio mutations, file uploads) recorded in `audit_logs`.
