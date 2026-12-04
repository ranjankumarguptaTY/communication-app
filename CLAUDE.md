# Rhetora - Engineering Rules

Rhetora is an AI-scored English **communication and mock-interview** platform: admin-configurable
skills and practice modules, gated module assessments, an AI mock-interview simulator, the Rhetora Communication
Index (RCI, 0-1200) with verifiable certificates, and institution dashboards.

Stack: **React + TypeScript (Vite)** in `frontend/`, **Python FastAPI** in `backend/`, **MongoDB**.

Skills and modules are data, not code: they live in the `skills` and `modules` collections and are
managed through `app/modules/catalog`. Backend code reads them through `catalog.registry`
(cached); the frontend reads them through `features/catalog/api.ts`. Never hard-code a module
or skill list, key or count in either app.

## Non-negotiable rules for every new or changed file

1. **Max 500 lines per file.** If a file approaches the limit, split it by responsibility
   (e.g. `service.py` -> `service.py` + `scoring.py`; a page -> page + child components).
   Run `python scripts/check_file_length.py` from the repo root before committing.
2. **Layered architecture (backend).** Each feature lives in `backend/app/modules/<feature>/`:
   - `router.py` - HTTP only: parse request, call service, return schema. No DB access.
   - `service.py` - business rules. No FastAPI imports except `HTTPException` via `app.core.errors`.
   - `repository.py` - the only place that talks to MongoDB for that feature.
   - `schemas.py` - Pydantic request/response models. Never return raw Mongo documents.
3. **Feature-based structure (frontend).** `src/features/<feature>/` holds its `api.ts`,
   `components/`, `pages/` and hooks. Shared UI goes in `src/components/`, cross-cutting
   code in `src/lib/`. Pages never call axios directly - they use the feature's `api.ts`
   through TanStack Query hooks.
   Build screens from the kit in `src/components/ui/`, never hand-styled copies:
   `Button`/`ButtonLink` (never a `<Button>` inside a `<Link>`), `IconButton`, `Select` (one value)
   and `MultiSelect` (several; never a row of checkbox chips) - never a native `<select>` - 
   `TabbedPage`/`TabBar`,
   `Segmented` (either/or switches), `Toolbar` + `SearchBox` + `FilterMenu` + `ToolbarButton`
   (search, filters in a modal, actions - one row), `FixedPage` (list pages: title row and
   pagination pinned, the list scrolls), `Pagination pinned`, `BackLink`, `Breadcrumb`. Don't
   repeat a heading the page already shows (a trail appears only after drilling in).
   Page header pattern, every screen: row 1 = heading and subheading on one line
   (`PageHeader`, no buttons in it); row 2 = tabs or search/filters on the left, buttons on the
   right (`TabbedPage` tab row / `Toolbar`); then the content.
4. **Security**
   - Every endpoint is authenticated unless it is explicitly public (auth, plans, certificate
     verification, health). Use `CurrentUser`, `require_roles(...)` and `ActiveSubscriber` deps.
   - Never send answer keys to the client (`answer_index`, `answer`) - use the sanitisers.
   - Validate all input with Pydantic/zod; cap string lengths; never build Mongo queries from
     raw user dicts (prevents operator injection).
   - Passwords: argon2 via `pwdlib`. Access token: short-lived JWT held in memory on the
     client. Refresh token: opaque, hashed in DB, rotated, httpOnly + SameSite=Strict cookie.
   - Secrets only via environment variables (`.env`, never committed). No secrets in logs.
   - Rate-limit auth and AI-backed endpoints.
5. **Responsive - every screen, every orientation.** No page or component ships until it
   works at all three breakpoints *and* in both orientations:
   - mobile portrait 360-430px, mobile landscape (short viewports, <=500px tall)
   - tablet 768-1024px, portrait and landscape
   - desktop 1280px and up
   Rules: mobile-first CSS (base styles are the smallest screen; add `sm: md: lg: xl:`
   upward, never `max-*` as the default). Never a fixed pixel width on a layout container - 
   use `w-full` + `max-w-*`. Never `100vh` for full-height panels (mobile browser chrome
   breaks it) - use `100dvh`/`min-h-dvh`. Tap targets >=44px. No horizontal scroll at 360px.
   Use `svh`/`dvh` units and `@media (orientation: landscape)` for recording screens so the
   record button stays reachable. Tables scroll inside their own container; dashboards
   collapse to stacked cards below `md`. Respect `prefers-reduced-motion`.
6. **Theming - one file per theme, swap and done.** Every colour, radius, shadow and font
   is a CSS variable declared in `src/styles/themes/<name>.css` using the *same variable
   names*. To add a theme: copy `light.css`, change the values, register it in
   `src/styles/themes/index.ts`. Nothing else changes. No hard-coded hex/rgb anywhere in a
   component or Tailwind class - use the semantic tokens (`bg-surface`, `text-fg-muted`,
   `border-border`, `bg-primary`...). A raw colour in a component is a bug.
7. **Packages:** use the latest stable versions; pin exact versions in
   `backend/requirements.txt` and `frontend/package.json`.
8. **Quality:** type hints everywhere in Python, `strict` TypeScript, no `any`. Add/extend tests
   in `backend/tests/` for scoring and security logic.

9. **Roles, organisations and permissions - every feature ships with its toggle.**
   - Roles: `super_admin` (the whole application, always full access), the management roles
     `admin | manager | trainer`, and `learner` (no management access).
   - The `institutions` collection *is* the organisation. One document, `key: "platform"`,
     `is_global: true`, is the application's own organisation: never list it, never let a
     customer see it (it shows only as "Platform team" in the staff picker). Students who
     register themselves join it, so its staff manage them (batches, students, analytics,
     course approvals) through the organisation console.
   - Permissions are data: `app/domain/permissions.py` declares each `Feature` (key, label,
     scope `platform`, `organization` or `any`, the levels it supports from
     `none < read < write < full`) and `DEFAULT_GRANTS` per management role; the super admin
     edits them under Admin -> Permissions (`role_permissions` collection). Platform-scoped
     features only apply to platform-team staff; organisation-scoped features apply inside
     any organisation (the platform team gets them too, except `staff`); `any` applies everywhere.
   - **Whenever a feature is added:** add a `Feature` entry plus a default grant for every
     management role, guard each endpoint with `Depends(require("<feature>", "<level>"))`
     (read for GET, write for create/update, full for delete or suspend), and gate the
     frontend with `can()` / `usePermission()` from `features/auth/permissions.ts` (nav item
     `feature`, buttons by level). The new toggle then appears in the permission screen by
     itself. `tests/test_permissions.py` fails if a management endpoint has no guard.
   - Staff can never hand out a role whose grants they do not already hold (`covers`).
   - Staff accounts are made only by staff (Team / Admin -> Staff) with a temporary password; students
     onboarded in bulk get one too. Until the user sets their own (`/set-password`), `get_current_user`
     allows only `/auth/me` and `/auth/change-password`. Self-registration is for students only.
   - **Branches** are data (`branches`, `app/modules/branches`, feature `branches`): the registration
     form lists the active ones plus "Other", which shows a text box; the server stores a listed branch
     under its listed spelling and checks a typed one (`branches.service.resolve`). Renaming a branch
     renames it on its students. Never hard-code a branch list.
   - **Batch rules** (`domain/batch_rules.py`, `institutions/batch_rules.py`): a batch may carry a rule
     (branch and/or pass-out year). A new student - self-registered, or onboarded without a batch - joins
     the one batch whose rule matches most specifically; when several match equally (sections) they wait
     in `batch_choices` until staff pick one on the Batches screen. "Add matching students" adds those in
     no batch.
   - **Courses and enrollments.** Courses are data (`courses`, `app/modules/courses`, cached in
     `courses.registry`); what a course opens is a list of feature grants chosen from the fixed
     `FEATURES` in `app/domain/courses.py` (practice, tests, HR interview, group discussion,
     certificate, each IELTS section), each with an optional limit per day/week/month/total.
     Registration is for students only: they pick one or more open courses, and each becomes a
     `pending` enrollment in their organisation that its staff approve (`enrollments` feature,
     Course approvals screen). Every student course endpoint depends on
     `in_course("<feature>")` from `api/deps.py`: it reads the `X-Course` header and allows only an
     approved enrollment whose course includes the feature; endpoints that use up a limit take
     `within_limit("<feature>")` instead (counters in `enrollments/limits.py`, one per feature, read
     from that feature's own collection). Questions come from the course's `question_pools`. On the
     frontend wrap course screens in `CourseGate anyOf={[...]}`, read the course with `useCourse()`
     (`has`/`opens`/`pending`), and give learner nav items `courseFeatures` - the student menu shows
     only what the active course gives. A new feature needs a `FeatureDef`, a counter if it can be
     limited, its guard, and its nav item. Never hard-code a course key or list. Joining another organisation later
     means new enrollments in that organisation: nothing assumes a single organisation.
10. **API performance.** Target under 300 ms for every non-AI endpoint (the middleware
    logs `SLOW` above 500 ms and sends `Server-Timing`). No N+1 queries: batch with `$in`
    or an aggregation pipeline, never a query per row in a loop. Every filter or sort used
    by a list has an index in `app/db/indexes.py`. Project only the fields you need.
11. **Pagination.** Any list that can grow takes `Pagination` (+ `SearchQuery` when
    searchable) from `app/core/pagination.py` and returns `Page[T]`
    (`items,total,page,size,pages`, size <= 100). Never return an unbounded list. On the
    frontend use `Page<T>` from `lib/pagination.ts`, the shared `<Pagination>` control,
    `keepPreviousData`, and debounce search inputs (`useDebounced`). Pickers that need
    "all" options request one page of 100.

12. **Question bank and tests.** Questions live in `questions` (`app/modules/questions`), shaped
    like TF's Question + Version + Solution merged into one document. Editing updates the question
    in place - never create versions. Every question sits under Component (skill) -> Module -> Area ->
    Topic and carries `applications` (course keys, checked against `courses`). Students only ever get a question
    through `questions/view.to_view` (built from an allow-list - no answer key, for any type), and
    marks always come from the stored question. A new question type needs: the enum and its family in
    `app/domain/questions.py`, rules in `validation.py`, scoring in `evaluation.py`, bulk columns in
    `bulk_columns.py`, an editor family and an answer component on the frontend, and tests in
    `tests/test_questions.py`. Bulk upload is all-or-nothing with per-row errors. Practice and tests
    draw only `approved` questions; tests resolve their questions when saved. Every assigned test
    belongs to a `course` chosen by staff: its questions come from that course's `question_pools`,
    and students see it only while working in that course (`X-Course`). Who it reaches (`tests/audience.py`): a test
    made by the super admin or platform team has `audience: "all"` and reaches every
    organisation's students; an organisation's test reaches only its own. Inside that, it goes to
    everyone or to any of the chosen batches, branches or pass-out years (never named students);
    results always count under the student's own organisation.
13. **Analytics** (`app/modules/analytics`). Submitting a test writes one `item_results` row per
    graded question (with its component/module/area/topic) - the trees read only that, never
    unwound attempts. Test tree: Test -> Question -> Component -> Module -> Area -> Topic (students:
    their own; staff: assigned tests, by year/branch/batch/student). Every row carries a `pillar`
    (`tests | practice | ielts | interview`) and the trees take `pillar`; practice, IELTS and
    interview rows are built in `analytics/pillars.py`. Every result (attempts, `item_results`,
    interviews, discussions, IELTS answers) carries the `course` it was done in; older records are
    tagged once by `db/course_backfill.py`. Performance (`analytics/performance.py`): overall, then
    `group_by` year/branch/batch/student, drilling Year -> Branch -> Batch -> Student, over assigned
    tests plus practice, interview prep and the IELTS band; `course` narrows to one course (its
    approved students and its results), and each student opens their scores course by course
    (`/analytics/performance/students/{id}`). The staff test tree takes `course` too. Never
    hard-code a course here: options come from `courses`. Anything new that grades a student must
    carry `course` and write `item_results` rows (`analytics.service.record` for test
    attempts, `pillars.record_rows` otherwise). IELTS prep (`app/modules/ielts`, bands in
    `app/domain/ielts.py`) draws questions marked for the `ielts` pool.
14. **Interview prep** (`app/modules/interview`, `resumes`, `discussions`). Resumes keep only the
    extracted text (PDF via pypdf, DOCX by regex over the zip's XML, never an XML parser; size and
    page caps in `resumes/extract.py`); the file is never stored. Interviews are AI HR rounds: the
    student types the role; a pasted job description and the saved resume are optional. Group discussions: three AI participants + moderator, the student's turns
    capped, AI lines validated (never `you`/`moderator`), offline fallbacks for every AI call.
    Anything a student typed or uploaded goes to the model inside tags, as data only.
    The HR interview and the GD run on Rhetora's agents (`app/ai/rhetora_agents.py`,
    `interview/agent.py`, `discussions/agent.py`; one JSON body per call, the whole state each
    time, the student is always "Student"); interview scores stay hidden until `final`. Tests
    never call the real agents (`tests/conftest.py`).
15. **AI and speech.** Question scoring tries TF's AI service first (`app/ai/agent_platform.py`,
    same endpoints and agents TF uses), then Claude, then the offline scorer - never a made-up
    score. The five types TF has no fitting scorer for (email, passage recall, repeat sentence,
    fill missing word, error correction) go to TF's generic rubric agent with their marking
    rules and answer key in the request (`app/ai/rubric_agent.py`). Spoken answers are transcribed by Whisper, English only (`app/modules/speech`), and
    the audio is never stored. **Listening is text only:** no audio files are uploaded or kept;
    a question stores what the student hears in `resource.audio_script`, and the server reads it
    aloud with Piper (offline neural voice, `speech/tts.py`, MP3, in-memory cache only) behind a
    signed, expiring link (`/speech/listen/{token}`). The script is never sent to the browser.
    The scorers always get what the student heard (`questions/clip_text.py`; older questions
    with a recording are transcribed once into `clip_text`).
    Agents still to build: `docs/AI_AGENTS.md`.

## Commands

- Backend: `cd backend; python -m venv .venv; .venv\Scripts\pip install -r requirements.txt; .venv\Scripts\uvicorn app.main:app --reload`
- Backend tests: `cd backend; .venv\Scripts\python -m pytest`
- Listening voice (once, 63 MB): `powershell -ExecutionPolicy Bypass -File scripts\get_tts_voice.ps1`
- Frontend: `cd frontend; npm install; npm run dev` (proxies `/api` to `http://localhost:8000`)
- Frontend checks: `npm run typecheck; npm run lint; npm run build`
