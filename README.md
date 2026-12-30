# CareerMatch AI

An explainable, full-stack **AI-powered Resume Screening, Live Job Discovery, and Career Recommendation Platform** built with **Next.js (App Router, TypeScript, Tailwind CSS)** and **FastAPI (Python, SQLAlchemy, NLP/ML)**.

Designed in a cohesive **Electric Blue (`#0047FF`)** and **Warm Cream (`#FFF8E7`)** aesthetic with subtle graph-paper grids, rounded 20–28px cards, and crisp outlined pill badges.

---

## Key Features

- **Secure Auth & Privacy**: Argon2id password hashing, JWT HttpOnly cookies + Bearer tokens, password reset flow, strict cross-user ownership checks, private resume file storage, and full permanent account/data deletion.
- **Resume Upload & Hybrid Extraction**: Drag-and-drop PDF/DOCX upload with extension & magic-byte validation. Extracts contacts, summary, skills with evidence, education, experience, internships, projects, certifications, and achievements without inventing missing facts.
- **Interactive Profile Review**: Manually edit and confirm every extracted field, skill, and career preference before matching.
- **Explainable Resume Analyzer**: Evaluates completeness, skill coverage, experience/project/education relevance, readability, and ATS-friendly structural checks—with clear reasoning and an explicit disclaimer that it is an internal quality index (not an employer ATS score).
- **Real Live Job Discovery (No Fake Data)**:
  - **Greenhouse Job Board API** (`GET https://boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true`)
  - **Lever Postings API v0** US & EU (`GET https://api.lever.co/v0/postings/{site}?mode=json` / `api.eu.lever.co`)
  - **Ashby Posting API** (`GET https://api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true`)
  - **JSON-LD `schema.org/JobPosting` + BeautifulSoup** extractor for public career pages (respects `robots.txt`, skips CAPTCHAs without bypass)
  - Optional **Playwright** renderer and configurable **Search Provider API** (`brave`, `serpapi`, `tavily`, `google_cse`)
  - Full SSRF protection, exponential backoff, SHA-256 deduplication, stale/expired freshness tracking, and transparent `job_source_runs` logging.
- **Hybrid Job Matching Engine**: Required skills (35%), semantic similarity via local Sentence Transformers or TF-IDF cosine fallback (25%), experience compatibility (15%), role alignment (10%), education (5%), and candidate preferences (10%). Protected personal attributes are strictly excluded.
- **Your Best Career Match**: Spotlights #1 + Top 5 ranked live opportunities, or honestly reports when no listing clears the minimum compatibility threshold (`BEST_MATCH_MIN_SCORE`, default `45`).
- **Skills Gap & 30/60/90-Day Roadmap**: Separates verified resume skills from market-suggested gaps and builds a weekly plan linked to verified official documentation.

---

## Project Structure

```
careermatch-ai/
  frontend/       # Next.js 15 App Router, TypeScript, Tailwind CSS v4, Framer Motion, RHF + Zod, Vitest
  backend/        # FastAPI, SQLAlchemy 2, Alembic, Argon2id, PyPDF/python-docx, httpx/BS4, scikit-learn, pytest
  docs/           # API.md, ARCHITECTURE.md, DEPLOYMENT.md
  scripts/        # dev.ps1 (Windows), dev.sh (macOS/Linux)
  docker-compose.yml
  .env.example
```

---

## Quick Start (Local Development)

### 1. Configure Environment
```bash
cp .env.example .env
```
By default, local development uses SQLite (`sqlite:///./careermatch.db`) and runs fully in deterministic NLP + TF-IDF fallback mode with **no API keys required**.

### 2. Backend (FastAPI)
```bash
cd backend
uv venv .venv
# Windows: .venv\Scripts\Activate.ps1   |   macOS/Linux: source .venv/bin/activate
uv pip install -r requirements.txt
# Optional heavy ML / Postgres / Playwright extras:
# uv pip install -r requirements-ml.txt

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
API docs: `http://localhost:8000/docs`

### 3. Frontend (Next.js)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 4. Convenience Launch Scripts
- Windows (double-click or run from root): `start.bat` (or `.\scripts\dev.ps1`)
- macOS/Linux: `./scripts/dev.sh`

### 5. Docker Compose (PostgreSQL + pgvector)
```bash
docker compose up --build
```

---

## Running Tests

Backend:
```bash
cd backend
pytest -v
```

Frontend:
```bash
cd frontend
npm run typecheck
npm test
npm run build
```

---

## Optional Credentials
| Variable | Purpose |
| --- | --- |
| `LLM_PROVIDER` + `LLM_API_KEY` + `LLM_MODEL` | Optional LLM enrichment (`openai_compatible`, `anthropic`, or `gemini`) |
| `SEARCH_PROVIDER` + `SEARCH_API_KEY` (+ `GOOGLE_CSE_ID`) | Optional web search discovery (`brave`, `serpapi`, `tavily`, `google_cse`) |
| `SMTP_HOST` / `SMTP_USER` / `SMTP_PASSWORD` / `SMTP_FROM_EMAIL` | Optional password reset email delivery |
| `PLAYWRIGHT_ENABLED=true` | Enable headless rendering for JS-only public career pages permitted by `robots.txt` |

See [docs/API.md](docs/API.md), [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md), and [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for full details.
