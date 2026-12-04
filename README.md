# Rhetora

English **communication practice and mock interviews**, scored by AI: admin-configurable
skills and practice modules, gated module assessments, a mock-interview room with per-answer feedback, the
**Rhetora Communication Index (RCI, 0-1200)** with verifiable certificates, and institution
dashboards.

- **Frontend** - React 19 + TypeScript + Vite + Tailwind CSS 4 (`frontend/`)
- **Backend** - Python 3.12+ / FastAPI + PyMongo async (`backend/`)
- **Database** - MongoDB

Engineering rules that every change must follow live in [CLAUDE.md](CLAUDE.md).

## What is in it

| Area | What it does |
| --- | --- |
| Catalogue | Skills (Speaking, Writing, ...) and the modules inside them are stored in MongoDB and managed by super admins under Admin -> Catalogue: create, edit, reorder, publish/unpublish, delete. The first boot seeds 5 skills and 11 modules (`backend/app/content/catalog_defaults.py`) |
| Practice | Each module uses one of four exercise types - say a sentence, multiple choice, arrange the words, or an AI-scored open response (spoken or typed, with an editable rubric) |
| Scoring | Speech matched word by word in the browser; AI scoring for open responses with a deterministic offline fallback |
| Gating | A module unlocks its assessment at 80% rolling accuracy over the last 10 attempts; passing at 80% completes it |
| RCI | Eight dimensions x 150 points. Complete all modules to sit the Grand Assessment and earn a certificate |
| Certificates | Public verification by code (`RCI-XXXX-XXXX`) at `/verify/<code>` - no sign-in needed |
| Interviews | AI interview simulator with per-answer feedback and a closing report |
| Organisations | Groups, bulk onboarding, cohort analytics, XLSX export, assigned mock papers, and the organisation's own team |
| Admin | Organisations, the skill/module catalogue, platform and customer staff, accounts, and the permission matrix |
| Permissions | Admins, managers and trainers get `none / read / write / full` per feature, edited by the super admin under Admin -> Permissions |

## Running it

On Windows, `run.bat` at the repo root does the whole thing: it starts the
MongoDB service if it is stopped, then opens one window for the API on **8005**
and one for the web app on **5176**. Close those two windows to stop the
servers. The steps below are the same thing by hand.

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements.txt
copy .env.example .env
.venv\Scripts\uvicorn app.main:app --reload
```

The API serves on `http://localhost:8000`, docs at `/docs` (disabled when
`ENVIRONMENT=production`). MongoDB must be reachable at `MONGODB_URI`.

`ANTHROPIC_API_KEY` is optional: without it every AI-scored exercise falls back to the
deterministic heuristic scorer in `app/ai/heuristics.py`, so the whole app still works.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

Vite serves on `http://localhost:5176` and proxies `/api` to the backend.
If the API runs somewhere other than `http://127.0.0.1:8000` (port 8000 is often
taken on Windows), put the real address in `frontend/.env.local`:

```
VITE_API_PROXY=http://127.0.0.1:8005
```

and start uvicorn with a matching `--port`. The dev server's own port is
`strictPort`, so change it in `frontend/vite.config.ts` and add the new origin
to `CORS_ORIGINS` in `backend/.env` together.

### Local MongoDB

The backend needs a running `mongod` on `MONGODB_URI` (default
`mongodb://127.0.0.1:27017`). On Windows the installer registers a service:

```powershell
Get-Service MongoDB; Start-Service MongoDB
```

On first boot the API creates its indexes, seeds the exercise catalogue, and
creates the super admin from `BOOTSTRAP_ADMIN_EMAIL` / `BOOTSTRAP_ADMIN_PASSWORD`.
Use a real-looking domain for that email - `.local` and other reserved suffixes
are rejected by the email validator.

### Paid plans (parked)

Pricing is switched off for now. With `BILLING_ENABLED=false` (backend `.env`)
every signed-in user has full access and `GET /subscriptions/plans` returns 404;
with `VITE_BILLING_ENABLED=false` (frontend `.env.local`) the Pricing page, nav
link, plan notices, licence-length picker and "Grant 12 months" button are
hidden. All the subscription code is still there - set both flags to `true`
and restart to bring pricing back.

### Checks

```powershell
cd backend; .venv\Scripts\python -m pytest
```

```powershell
cd frontend; npm run typecheck; npm run lint; npm run build
```

```powershell
python scripts\check_file_length.py
```

## Layout

```
backend/app/
  ai/           Anthropic client, prompts, schemas, offline heuristics
  api/          Router aggregation and auth dependencies
  core/         Config, security, errors, middleware
  db/           Mongo client, indexes, seeds
  domain/       Module catalogue, dimensions, thresholds - one source of truth
  modules/<feature>/
    router.py       HTTP only
    service.py      business rules
    repository.py   the only place that touches MongoDB
    schemas.py      Pydantic request/response models

frontend/src/
  app/          Routes and guards
  components/   Shared UI primitives and brand
  features/<feature>/   api.ts, hooks, components
  layouts/      Marketing, app and institution shells
  pages/        Route components
  styles/themes/        One CSS file per theme
```

## Security

- Access token: short-lived JWT, **in memory on the client only**.
- Refresh token: opaque, SHA-256 hashed in the database, rotated on every use, httpOnly +
  SameSite=Strict cookie scoped to `/api/v1/auth`. Reuse of a rotated token revokes the
  whole family.
- Passwords: argon2id via `pwdlib`; accounts lock after 5 failed attempts.
- Every endpoint is authenticated unless explicitly public (auth, plans, certificate
  verification, health).
- Roles: `super_admin` (the application owner), `admin`, `manager`, `trainer` (management
  staff, each belonging to an organisation) and `learner`. The application itself is a
  hidden organisation (`key: "platform"`); its staff run the platform, everyone else's
  staff run their own organisation only. What each management role may do is a per-feature
  level in the `role_permissions` collection, checked by `require(feature, level)` on every
  endpoint. Staff cannot assign a role with more access than they hold.
- Every list endpoint is paginated (`page`, `size` <= 100) and returns
  `{items, total, page, size, pages}`.
- Answer keys are stripped server-side before any exercise reaches the client.
- Learner text is wrapped in data tags before it reaches the model, and the system prompt
  forbids following instructions inside it.
- Secrets come from environment variables only.

## Theming

Every colour, radius, shadow and font is a CSS variable in
`frontend/src/styles/themes/<name>.css`. To add a theme: copy `light.css`, change the
values, keep the variable names, and register it in `frontend/src/styles/themes/index.ts`.
Nothing else changes. A raw hex colour in a component fails lint.

## Responsive

Mobile-first, tested at 360-430px (portrait and landscape), 768-1024px and 1280px+.
`dvh` units rather than `vh`, 44px tap targets, tables that scroll inside their own
container, dashboards that collapse to cards below `md`, and `prefers-reduced-motion`
respected throughout.
