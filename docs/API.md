# CareerMatch AI API Reference

Interactive OpenAPI / Swagger UI is automatically served at `http://localhost:8000/docs` (ReDoc at `/redoc`).

Base prefix: `/api`

## Health
- `GET /api/health` — Service status, DB dialect (`sqlite` / `postgresql`), `pgvector` availability, LLM/search integration status.

## Authentication (`/api/auth`)
- `POST /api/auth/register` — Create user + empty candidate profile; sets HttpOnly session cookie and returns Bearer token.
- `POST /api/auth/login` — Verify Argon2id password hash and issue session cookie + token.
- `POST /api/auth/logout` — Clear session cookie.
- `GET /api/auth/me` — Return currently authenticated user.
- `POST /api/auth/password-reset/request` — Create single-use SHA-256-hashed reset token; sends email via SMTP when configured (in `APP_ENV=development` + `DEBUG=true` without SMTP, surfaces `dev_reset_token`).
- `POST /api/auth/password-reset/confirm` — Consume reset token and update password.
- `DELETE /api/auth/account` — Permanently delete account, uploaded resume files, profile, matches, saved jobs, and roadmaps.

## Resumes & Profile (`/api/resumes`, `/api/profile`)
- `GET /api/profile` — Fetch authenticated candidate profile and skills.
- `PATCH /api/profile` — Update profile fields, skills, or career preferences.
- `GET /api/resumes` — List resumes owned by current user.
- `POST /api/resumes/upload` — Multipart upload (`.pdf` or `.docx`, max 10 MB, magic-byte check, private storage). Automatically extracts text, parses structured fields, syncs profile, and runs quality evaluation.
- `GET /api/resumes/{id}` — Retrieve single resume metadata, extracted text, structured JSON, and latest analysis.
- `GET /api/resumes/{id}/file` — Auth-gated private download of original resume document.
- `POST /api/resumes/{id}/analyze` — Re-run internal quality analysis against latest profile and active market skills.
- `PATCH /api/resumes/{id}/profile` — Edit & confirm extracted resume profile fields, skills, and preferences.
- `DELETE /api/resumes/{id}` — Delete resume record and stored file.

## Jobs & Live Discovery (`/api/jobs`)
- `GET /api/jobs` — Paginated listing of active verified jobs (supports `query`, `location`, `workplace_type`, `employment_type`, `fresher_only`, `internship_only`, `sort_by`, `page`, `page_size`).
- `POST /api/jobs/search` — Full structured search with skills array, salary bounds, experience level, company, stale toggle, and sort options.
- `GET /api/jobs/{id}` — Detailed job listing with source URL, apply URL, verification timestamp, skills, and overlay fields.
- `POST /api/jobs/discover` *(auth required)* — Live discovery across official Greenhouse, Lever (US/EU), Ashby feeds, permitted JSON-LD career pages, and optional search API adapter. Logs every source run transparently in `job_source_runs`.
- `POST /api/jobs/refresh` *(auth required)* — Re-runs discovery (optional) and marks listings stale/expired by `last_verified_at` and `application_deadline`.
- `GET /api/jobs/sources/default` — Lists configured default public ATS board tokens.
- `GET /api/jobs/sources/runs` — Recent discovery run audit logs (including failures and blocked sources).

## Matching & Recommendations (`/api/matches`)
- `POST /api/matches/generate` *(auth required)* — Runs 6-dimension explainable matcher across active jobs.
- `GET /api/matches` *(auth required)* — Ranked match list (`min_score`, `sort_by`: `score` | `newest` | `salary`).
- `GET /api/matches/best` *(auth required)* — Top 5 + #1 spotlight. Returns `has_suitable_match: false` when top score is below `BEST_MATCH_MIN_SCORE` (default `45`).
- `GET /api/matches/{job_id}/explanation` *(auth required)* — Full breakdown and reasoning (computes on demand if absent).
- `POST /api/matches/compare` *(auth required)* — Side-by-side comparison of 2–4 jobs (`shared_matched_skills`, `distinct_gaps`).

## Career Growth & Roadmap (`/api/career`)
- `POST /api/career/gap-analysis` *(auth required)* — Compares verified resume skills against real discovered job skill demand (or labeled baseline when zero jobs match).
- `POST /api/career/roadmap` *(auth required)* — Generates & persists 30/60/90-day learning roadmap with weekly plan and verified official doc URLs.
- `GET /api/career/roadmap` *(auth required)* — Lists saved career roadmaps for the authenticated user.

## Saved Jobs & Dashboard
- `POST /api/saved-jobs` / `GET /api/saved-jobs` / `DELETE /api/saved-jobs/{id}` *(auth required)*
- `GET /api/dashboard/overview` *(auth required)* — Aggregated KPIs, latest analysis, best match, missing skills, roadmap summary, and discovery activity.
