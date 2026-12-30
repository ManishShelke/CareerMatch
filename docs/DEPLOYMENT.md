# Production Deployment Guide

## 1. Environment Secrets
Copy `.env.example` to `.env` and set strong production values:
- `APP_ENV=production`
- `DEBUG=false`
- `COOKIE_SECURE=true` (requires HTTPS)
- `SECRET_KEY`: generate using `python -c "import secrets; print(secrets.token_urlsafe(48))"`
- `POSTGRES_PASSWORD`: strong random password
- `CORS_ORIGINS`: exact production frontend origin (e.g. `https://careermatch.yourdomain.com`)

## 2. Docker Compose (PostgreSQL + pgvector)
```bash
docker compose up --build -d
```
The backend container automatically executes `alembic upgrade head` before starting `uvicorn`.

## 3. Optional ML & Search Enhancements
- Install `backend/requirements-ml.txt` to enable `spacy` (`python -m spacy download en_core_web_sm`), `sentence-transformers` (`all-MiniLM-L6-v2`), `pymupdf`, and `playwright`.
- Configure `LLM_PROVIDER` (`openai_compatible`, `anthropic`, or `gemini`) and `LLM_API_KEY` to enable optional LLM-enhanced resume extraction/review and roadmap synthesis.
- Configure `SEARCH_PROVIDER` (`brave`, `serpapi`, `tavily`, or `google_cse`) and `SEARCH_API_KEY` (+ `GOOGLE_CSE_ID` for Google CSE) to broaden live URL discovery beyond the built-in public ATS board adapters.
- Configure `SMTP_HOST`, `SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM_EMAIL`, and `FRONTEND_URL` for production password reset email delivery.

## 4. Operational Notes
- Store `backend/storage/resumes` on encrypted persistent volume storage with daily backups.
- Terminate TLS at a reverse proxy (Caddy, Nginx, Cloudflare, or managed ingress) and forward `X-Forwarded-For` cleanly.
- If scaling horizontally across multiple backend replicas, move the rate limiter store from in-memory to Redis.
