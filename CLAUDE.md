# Articula — Engineering Rules

Articula is an AI-scored English proficiency platform: 11 practice modules, gated module
assessments, an AI interview simulator, the Articula Proficiency Score (APS, 0–1200) with
verifiable certificates, and institution dashboards.

Stack: **React + TypeScript (Vite)** in `frontend/`, **Python FastAPI** in `backend/`, **MongoDB**.

## Non-negotiable rules for every new or changed file

1. **Max 500 lines per file.** If a file approaches the limit, split it by responsibility
   (e.g. `service.py` → `service.py` + `scoring.py`; a page → page + child components).
   Run `python scripts/check_file_length.py` from the repo root before committing.
2. **Layered architecture (backend).** Each feature lives in `backend/app/modules/<feature>/`:
   - `router.py` — HTTP only: parse request, call service, return schema. No DB access.
   - `service.py` — business rules. No FastAPI imports except `HTTPException` via `app.core.errors`.
   - `repository.py` — the only place that talks to MongoDB for that feature.
   - `schemas.py` — Pydantic request/response models. Never return raw Mongo documents.
3. **Feature-based structure (frontend).** `src/features/<feature>/` holds its `api.ts`,
   `components/`, `pages/` and hooks. Shared UI goes in `src/components/`, cross-cutting
   code in `src/lib/`. Pages never call axios directly — they use the feature's `api.ts`
   through TanStack Query hooks.
4. **Security**
   - Every endpoint is authenticated unless it is explicitly public (auth, plans, certificate
     verification, health). Use `CurrentUser`, `require_roles(...)` and `ActiveSubscriber` deps.
   - Never send answer keys to the client (`answer_index`, `answer`) — use the sanitisers.
   - Validate all input with Pydantic/zod; cap string lengths; never build Mongo queries from
     raw user dicts (prevents operator injection).
   - Passwords: argon2 via `pwdlib`. Access token: short-lived JWT held in memory on the
     client. Refresh token: opaque, hashed in DB, rotated, httpOnly + SameSite=Strict cookie.
   - Secrets only via environment variables (`.env`, never committed). No secrets in logs.
   - Rate-limit auth and AI-backed endpoints.
5. **Responsive — every screen, every orientation.** No page or component ships until it
   works at all three breakpoints *and* in both orientations:
   - mobile portrait 360–430px, mobile landscape (short viewports, ≤500px tall)
   - tablet 768–1024px, portrait and landscape
   - desktop 1280px and up
   Rules: mobile-first CSS (base styles are the smallest screen; add `sm: md: lg: xl:`
   upward, never `max-*` as the default). Never a fixed pixel width on a layout container —
   use `w-full` + `max-w-*`. Never `100vh` for full-height panels (mobile browser chrome
   breaks it) — use `100dvh`/`min-h-dvh`. Tap targets ≥44px. No horizontal scroll at 360px.
   Use `svh`/`dvh` units and `@media (orientation: landscape)` for recording screens so the
   record button stays reachable. Tables scroll inside their own container; dashboards
   collapse to stacked cards below `md`. Respect `prefers-reduced-motion`.
6. **Theming — one file per theme, swap and done.** Every colour, radius, shadow and font
   is a CSS variable declared in `src/styles/themes/<name>.css` using the *same variable
   names*. To add a theme: copy `light.css`, change the values, register it in
   `src/styles/themes/index.ts`. Nothing else changes. No hard-coded hex/rgb anywhere in a
   component or Tailwind class — use the semantic tokens (`bg-surface`, `text-fg-muted`,
   `border-border`, `bg-primary`…). A raw colour in a component is a bug.
7. **Packages:** use the latest stable versions; pin exact versions in
   `backend/requirements.txt` and `frontend/package.json`.
8. **Quality:** type hints everywhere in Python, `strict` TypeScript, no `any`. Add/extend tests
   in `backend/tests/` for scoring and security logic.

## Commands

- Backend: `cd backend; python -m venv .venv; .venv\Scripts\pip install -r requirements.txt; .venv\Scripts\uvicorn app.main:app --reload`
- Backend tests: `cd backend; .venv\Scripts\python -m pytest`
- Frontend: `cd frontend; npm install; npm run dev` (proxies `/api` to `http://localhost:8000`)
- Frontend checks: `npm run typecheck; npm run lint; npm run build`
