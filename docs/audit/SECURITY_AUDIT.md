# Security Audit

- **Authentication:** `bcrypt` password hashing, `HS256` JWT access (`60m`) & refresh (`7d`) tokens.
- **Authorization & Isolation:** `get_current_user` dependency enforces `user_id == user.id` on all portfolios, watchlists, alerts, screeners, backtests, analyses, and research notes.
- **Upload Safety:** Chart uploads validate MIME type (`PNG`/`JPEG`/`WEBP`), 5 MB size cap, and SHA-256 digest.
- **Headers & Secrets:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy` middleware; zero API keys exposed in frontend or monitoring responses.
- **Hardening Needed:** Ensure new Decision History, AI Research, and Portfolio Stress-Test endpoints enforce user ownership / authentication cleanly.
