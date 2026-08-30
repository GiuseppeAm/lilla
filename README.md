# LillA

A personal head-hunter agent. LillA sources job postings from legal APIs, scores how well each
one fits a single user's CV and stated preferences, drafts a tailored application (CV sections +
cover letter) for review, and emails a digest of what's worth looking at. It never applies on
its own — every submission stays a manual, human decision.

This is a personal-use project built for one person, not a multi-tenant product. See
[CLAUDE.md](CLAUDE.md) for the full build/run contract and guardrails, and
[PROJECT.md](PROJECT.md) for the working design/decisions log.

## Non-negotiable guardrails

1. **Legal sourcing only.** No scraping of LinkedIn/Indeed or any ToS-forbidding site — official
   or aggregator APIs only, behind a common `JobSource` interface.
2. **Human-in-the-loop submission.** LillA prepares and stages applications; it never sends an
   outbound message to an employer without explicit per-item approval in the UI.
3. **CV integrity.** A tailored CV may reorder, re-emphasize, or rephrase — but only facts already
   present in the user's Master CV. No invented roles, dates, metrics, skills, or certifications.
4. **Data & secrets stay local/private.** Personal data never leaves the user's own deployment;
   all keys/tokens live in `.env` (never committed) or platform environment variables.
5. **GDPR-aware.** Processing is local/minimal; embeddings run on a local model, not a third-party
   API, for anything beyond what a step strictly needs.

## Stack

- Python 3.11+, FastAPI + Uvicorn, SQLAlchemy 2.0 + SQLite
- Anthropic Claude (Haiku for bulk pre-filtering, Sonnet for scoring rationale + tailoring)
- Local embeddings via `fastembed`/ONNX for semantic relevance
- APScheduler for the automatic scan/score/notify cadence
- Gmail API for the notification digest
- Frontend: Vite + vanilla TypeScript SPA, Italian/English i18n

## Sourcing channels

Adzuna, Jooble, JSearch, and TheirStack — each a `JobSource` connector, normalized and
deduplicated across sources. A career-page ATS watch-list (Greenhouse, Lever, Ashby, Workable,
SmartRecruiters, Recruitee) also exists but is currently hidden from the UI (see `PROJECT.md`).

## Running it locally

Backend:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload           # API at http://127.0.0.1:8000/api
```

Frontend (in `frontend/`):

```powershell
cd frontend
npm install
npm run dev        # dev server at http://127.0.0.1:5173, proxies /api to :8000
npm run build      # emits frontend/dist, served by the backend at /
```

Copy `.env.example` to `.env` and fill in the keys you have. `ANTHROPIC_API_KEY` is required for
CV extraction and scoring; every sourcing channel and Gmail digest key is optional and simply
skipped when unset.

## Status

Feature-complete as a personal project: sourcing, semantic + location gating, scoring, a
persistent daily/weekly automatic scan on a user-configured schedule, email digest, tailored
application drafting, and cost tracking against a monthly budget. Deployed on Railway behind
Basic Auth with a persistent volume. See `PROJECT.md` for the full history and what's
deliberately deferred (mobile polish, multi-user accounts, a feedback/rating loop).
