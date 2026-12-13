# Deployment Guide

## 1. Local & Docker Compose Stack
- `docker-compose.yml` provisions:
  - `postgres` (PostgreSQL 16 + Timescale-ready)
  - `redis` (Redis 7 for caching & rate-limit/worker coordination)
  - `backend` (FastAPI + Uvicorn/Gunicorn)
  - `frontend` (Vite build served via Nginx reverse proxy)

## 2. Environment Variables
Configured via `.env` (never committed; template in `.env.example`):
- `DATABASE_URL` (PostgreSQL in prod, SQLite supported for local dev/tests)
- `REDIS_URL`
- `JWT_SECRET_KEY`
- `TWELVE_DATA_API_KEY`, `FINNHUB_API_KEY`, `POLYGON_API_KEY`, `ALPHA_VANTAGE_API_KEY`, `FMP_API_KEY`, `COINGECKO_API_KEY` (optional)
- `OPENAI_API_KEY` / `GEMINI_API_KEY` (optional for LLM/Vision synthesis; deterministic engine works offline without LLM keys)

## 3. Production Hardening
- TLS termination at Nginx/Cloudflare, automated `pg_dump` backups, structured JSON logging, `/health` and `/ready` endpoints, and horizontal scaling of stateless FastAPI workers.
