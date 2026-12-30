# CareerMatch AI Architecture

```
Next.js 15 App Router (Electric Blue #0047FF / Warm Cream #FFF8E7)
   │  (REST / JSON + HttpOnly Session Cookie & Bearer Token)
   ▼
FastAPI Backend (/api/*)
   ├── Core Security: Argon2id, JWT, Rate Limiter, Security Headers, SSRF Guard
   ├── Resume Pipeline: Magic-byte validator → PyMuPDF/pypdf & python-docx → Hybrid NLP/spaCy/LLM Parser → Explainable Analyzer
   ├── Live Job Discovery:
   │     ├── Greenhouse Public Job Board API (boards-api.greenhouse.io/v1/boards/{token}/jobs?content=true)
   │     ├── Lever Public Postings API v0 (api.lever.co & api.eu.lever.co)
   │     ├── Ashby Posting API (api.ashbyhq.com/posting-api/job-board/{name}?includeCompensation=true)
   │     ├── JSON-LD schema.org/JobPosting + BeautifulSoup (robots.txt + SSRF + CAPTCHA-safe)
   │     ├── Optional Playwright JS renderer (disabled by default)
   │     └── Optional Search API adapter (Brave / SerpAPI / Tavily / Google CSE)
   ├── Normalizer: Skill split (required vs preferred), experience/salary parsing, SHA-256 dedup, freshness checks
   ├── Matching Engine:
   │     ├── Required skills (35%) + Semantic cosine (25%) + Experience (15%)
   │     ├── Role alignment (10%) + Education (5%) + Preferences (10%)
   │     └── Local Sentence Transformers with TF-IDF n-gram fallback
   ├── Career Advisor: Verified resume skills vs job-demand gaps → 30/60/90-day roadmap
   └── SQLAlchemy ORM → PostgreSQL (+ pgvector when enabled) or SQLite (local dev)
```

## Security Boundaries
1. **SSRF protection** (`app/core/ssrf.py`): validates URL scheme, rejects embedded credentials, numeric/hex IP tricks, reserved metadata hosts (`169.254.169.254`, `metadata.google.internal`), resolves DNS and rejects private/loopback/link-local/multicast/reserved IPs on every request **and** every redirect hop.
2. **Untrusted scraped content**: strips `<script>`, `<style>`, `display:none`/`visibility:hidden` nodes and redacts common prompt-injection phrases inside `<untrusted_data>` tags before optional LLM calls.
3. **Fairness**: matching strictly ignores gender, race, religion, caste, age, disability, and marital status.
4. **Private resume storage**: resumes are stored outside static web roots with random UUID filenames and served exclusively via auth-gated `GET /api/resumes/{id}/file`.
