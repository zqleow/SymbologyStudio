# Symbology Studio: configure, save and share map styles

A small full-stack app for managing how the
[Landscape Trees](https://services.arcgis.com/V6ZHFr6zdgNZuVG0/arcgis/rest/services/Landscape_Trees/FeatureServer/0)
point dataset is displayed: **map symbology** (point size and colour) and the
**attribute table** (column order and visibility). Configurations are stored by
a backend API, a **default** is applied on start-up, users **save** their own
and **share** them with others.

| | |
|---|---|
| Frontend | React 19, Vite, TypeScript, ArcGIS Maps SDK for JavaScript 5 (`frontend/`) |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2, Alembic (`backend/`) |
| Database | SQLite by default; PostgreSQL via Docker Compose; CI tests both |
| Docs | [Architecture](docs/architecture.md) · [API](docs/api.md) · [Decision records](docs/adr/README.md) · [Run, test & demo](docs/demo.md) |

---

## Contents

1. [Solution overview](#1-solution-overview)
2. [Architecture](#2-architecture)
3. [Local setup](#3-local-setup)
4. [API documentation](#4-api-documentation)
5. [Assumptions and trade-offs](#5-assumptions-and-trade-offs)
6. [Known limitations](#6-known-limitations)
7. [Further improvements](#7-further-improvements)
8. [Changes to the starter app](#8-changes-to-the-starter-app)
9. [AI usage disclosure](#9-ai-usage-disclosure)

---

## 1. Solution overview

### What a user can do

| Requirement | How it is met |
|---|---|
| **Symbology settings** | Turn on *size* and/or *colour*, choose a numeric field, and edit the stops (value → size, value → colour). **Suggest from data** reads the field's minimum and 95th percentile from ArcGIS to propose sensible stops; colour ramps (Greens, Viridis…) can be applied in one click. |
| **Attribute display settings** | Tick fields to show or hide them; move shown fields up or down to reorder. A filter box helps with the 56 fields. |
| **Predefined configuration** | A default ("Standard: height and carbon storage") is seeded by a database migration and loaded from `GET /configurations/default` when the app starts. |
| **Custom configurations** | Edits preview live on the map with an *Unsaved changes* badge and *Reset*. **Save** asks for a name (and optional description) and stores it via `POST /configurations`. Saved configurations appear under *My configurations* and can be reopened at any time. |
| **Sharing** | The owner can **create a share link** (*unlisted*: anyone with the link can open it) or **publish to everyone** (*public*: listed for all users). Links look like `/?share=o3K8NGLkjks0` and open the configuration directly. Others can save a copy, which records where it came from. |

A header control switches between demo users (`alice`, `bob`, `carol`) to
demonstrate ownership and sharing. See [assumptions](#5-assumptions-and-trade-offs).

### Highlights for reviewers

- **Server-side validation** in two layers. Pydantic checks the document's
  shape (ascending stops, hex colours, unique columns, no unknown properties).
  The service then checks the referenced **fields exist in the dataset and are
  numeric** where needed, using cached ArcGIS layer metadata.
- **Database-enforced rules**: one default per dataset (partial unique index),
  the default must be public, visibility values restricted (CHECK constraints).
- **Immutable, versioned documents**: a shared link is a stable snapshot;
  `schema_version` and upgrade functions let the format evolve without data
  migrations ([ADR 0006](docs/adr/0006-api-contract.md)).
- **Contract safety**: TypeScript types are generated from the backend's
  OpenAPI document, and CI fails if they are out of date.
- **Consistent errors**: RFC 9457 problem details everywhere.
- **Tests**: 44 backend tests (API, validation, persistence, migrations-vs-models
  drift), run on **SQLite and PostgreSQL**; 20 frontend unit tests for the pure
  logic.

---

## 2. Architecture

```mermaid
flowchart TB
  subgraph Browser["Browser: React + Vite (frontend/)"]
    Panel["Config panel<br/>pick, edit, save, share"] --> Hooks["useConfigurations<br/>saved vs draft"]
    Hooks --> Client["Typed API client<br/>(generated from OpenAPI)"]
    Hooks --> Apply["applyConfiguration()"] --> Map["ArcGIS map, legend, table"]
  end
  subgraph API["FastAPI (backend/)"]
    Routes["Routes<br/>Pydantic, problem+json"] --> Service["ConfigurationService<br/>access + sharing rules"]
    Service --> Repo["Repository<br/>SQLAlchemy"]
    Service --> Catalog["FieldCatalog<br/>cached field metadata"]
  end
  Client -- "REST /api/v1" --> Routes
  Repo --> DB[("SQLite or PostgreSQL")]
  Map -- "features, statistics" --> AGO[("ArcGIS Online")]
  Catalog -- "layer metadata" --> AGO
```

- **The browser** loads tree data straight from ArcGIS Online, as before. It
  fetches configurations from the API, keeps a *saved* copy and an editable
  *draft*, and applies the draft to the layer renderer and table template.
- **The API** is layered. Routes handle HTTP and validation, the service holds
  the business rules (who can read, save and share), and the repository holds
  all SQL. The field catalog supplies dataset metadata for validation.
- **The database** has one `configurations` table: queryable columns (owner,
  visibility, dataset, default flag, share slug) with constraints and indexes,
  and the display settings as a versioned JSON document.

The full document, with the starting-point diagram, deployment view, sequence
diagrams for start-up / save / share, the data model and the code layout, is in
**[docs/architecture.md](docs/architecture.md)**. The reasoning behind each
major choice is in the **[decision records](docs/adr/README.md)**.

---

## 3. Local setup

### Option A: run locally (SQLite, nothing else to install)

Prerequisites: **Node 20+**, **pnpm 9** (`corepack enable` picks the pinned
version), **[uv](https://docs.astral.sh/uv/)** and **Python 3.15** (pinned in
`backend/.python-version`; `uv` installs it if it is missing, so run
`uv self update` first if your `uv` is older than Python 3.15).

The backend's dependencies are managed with `uv`: they are declared in
`backend/pyproject.toml` (runtime, plus a `dev` group for tests, lint and type
checks) and locked in `backend/uv.lock`, so every machine, CI and the Docker
image install exactly the same versions.

```bash
# Terminal 1: API on http://localhost:8000 (creates backend/data/app.db and seeds the default)
cd backend
uv sync
uv run uvicorn app.main:create_app --factory --reload
```

```bash
# Terminal 2: app on http://localhost:5173 (proxies /api to port 8000)
cd frontend
pnpm install
pnpm dev
```

Open <http://localhost:5173>. API docs: <http://localhost:8000/docs>.

To use PostgreSQL instead, set `DATABASE_URL` (see `backend/.env.example`), e.g.
`DATABASE_URL=postgresql+psycopg://app:app@localhost:5432/symbology_studio`.

### Option B: everything in Docker (PostgreSQL)

```bash
docker compose up --build
```

- App: <http://localhost:8080> (nginx serves the build and proxies `/api`)
- API docs: <http://localhost:8080/docs>

It can run alongside Option A, which uses ports 5173 and 8000.

### Tests and checks

```bash
cd backend
uv run pytest                     # SQLite
TEST_DATABASE_URL=postgresql+psycopg://app:app@localhost:5432/test uv run pytest   # PostgreSQL
uv run ruff check . && uv run mypy
```

```bash
cd frontend
pnpm test          # unit tests (Vitest)
pnpm typecheck
pnpm sync:api      # regenerate openapi.json and src/api/schema.d.ts after API changes
```

CI ([.github/workflows/ci.yml](.github/workflows/ci.yml)) runs lint, type
checks and tests for the backend on SQLite and PostgreSQL, checks the API
contract is up to date, and type-checks, tests and builds the frontend.

### Configuration (environment variables)

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./data/app.db` | Database connection |
| `CORS_ORIGINS` | `["http://localhost:5173"]` | Allowed browser origins (only needed when not using the proxy) |
| `FIELD_VALIDATION` | `true` | Check field names against the dataset |
| `AUTO_MIGRATE` | `true` | Run migrations on start-up (compose runs them as a separate step instead) |

---

## 4. API documentation

- **Interactive (generated):** <http://localhost:8000/docs> (Swagger UI) and `/redoc`
- **OpenAPI document:** [`frontend/openapi.json`](frontend/openapi.json)
- **Guide with examples and validation rules:** [docs/api.md](docs/api.md)

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/v1/configurations/default` | Default configuration (applied on start-up) |
| GET | `/api/v1/configurations?scope=mine\|public\|all` | List (paginated) |
| GET | `/api/v1/configurations/{id}` | Read one (public, or yours) |
| POST | `/api/v1/configurations` | Save new (private), `201` + `Location` |
| POST | `/api/v1/configurations/{id}/publish` | Share as `unlisted` or `public` (owner only) |
| GET | `/api/v1/shared/{shareSlug}` | Open a share link |
| GET | `/api/v1/datasets`, `/api/v1/datasets/{id}/fields` | Dataset metadata |
| GET | `/api/v1/health` | Health and database type |

---

## 5. Assumptions and trade-offs

### Assumptions

| Assumption | Why it is reasonable | If wrong |
|---|---|---|
| **No real authentication is needed.** Users are identified by an `X-User-Id` header picked from demo users. | The brief does not mention auth; time is better spent on the feature. | Identity lives in two functions ([ADR 0004](docs/adr/0004-simulated-identity.md)); swap in OIDC/JWT validation. |
| **"Publish" means making it usable by others**, so two levels are offered: by link (`unlisted`) and listed for everyone (`public`). | Covers sharing with one colleague and with the whole team. | The model extends to per-user/group sharing with an ACL table. |
| **Saved configurations do not change.** | The brief excludes updates. Immutability also makes share links safe: what you shared is what others see. | Add revisions (see [improvements](#7-further-improvements)). |
| **The configuration schema in the starter is the contract.** It is kept unchanged (camelCase) and validated, not redesigned. | Keeps the provided `configure` semantics; columns listed = visible, in order. | `schema_version` allows evolving it safely. |
| **One dataset in the UI**, but every configuration carries a `datasetId`. | The brief has one dataset; this costs nothing and avoids a later migration. | Register datasets and add a picker; the API already filters by dataset. |
| **Size values are in points** (as in the starter's stops). | Matches the ArcGIS size visual variable. | Could add map-scale-dependent sizes. |

### Trade-offs

| Decision | Chosen | Instead of | Why / cost |
|---|---|---|---|
| Backend | **FastAPI** | Node/TS, Next.js API routes, Supabase | Validation and OpenAPI docs from the code. Costs a second language (mitigated by generated TS types). [ADR 0002](docs/adr/0002-fastapi-backend.md) |
| Frontend | **Keep Vite + React** | Next.js | ArcGIS is browser-only, so SSR adds nothing, and the starter change would be large. [ADR 0001](docs/adr/0001-separate-frontend-and-api.md) |
| Storage | **SQLite default + PostgreSQL** via SQLAlchemy/Alembic | Postgres only, JSON file, MongoDB | Zero-setup local runs plus a production path tested in CI. Costs a few portability shims. [ADR 0003](docs/adr/0003-database.md) |
| Data shape | **Columns for queryable attributes + JSON document for settings** | Fully normalised stops/columns tables | Settings are always read and written whole; a versioned document evolves more easily. Costs ad-hoc querying inside settings. |
| Sharing | **Unlisted links + public list, widen-only** | A single flag; ACLs; mutable live sharing | Simple, safe, covers the use cases. No "unshare" yet. [ADR 0005](docs/adr/0005-sharing-model.md) |
| Field validation | **On the server, fail open** if ArcGIS metadata is unavailable | Fail closed; trust the client | Bad field names are caught, but saving still works if ArcGIS is unreachable. A configurable alternative is documented. |
| Not-found vs forbidden | **404 for things you cannot see**, 403 only when you can see but not change | Always 403 | Does not reveal that private configurations exist. |
| Migrations | **Seed the default in a migration**; compose runs `alembic upgrade` before the server | Seed at app start-up | Every environment gets an identical, versioned default; no race between replicas. |
| Draft vs saved | **Edits preview live; saving creates a new record** | Auto-save; edit in place | Users can experiment freely; nothing changes for others until they save and share. |
| Sync endpoints | **Synchronous SQLAlchemy** in FastAPI's thread pool | Async driver | Simpler code; plenty for this load. Switch to async if concurrency grows. |
| Stop suggestions | **Minimum to 95th percentile** | Minimum to maximum | Outliers (one huge tree) would otherwise squash most points into one size. Falls back to max if percentiles are unsupported. |

---

## 6. Known limitations

- **Identity is simulated and not secure.** Anyone can send any `X-User-Id`.
  Fine for a demo, not for production.
- **No update, delete or unshare.** Out of scope per the brief; sharing only widens.
- **No rate limiting, quotas or abuse protection** on saving or sharing.
- **Field metadata is cached per process** (1 hour). Schema changes to the
  ArcGIS layer take up to an hour to be noticed; several API replicas cache
  separately.
- **Fail-open validation**: if ArcGIS is unreachable while saving, field names
  are not checked (shape validation still applies).
- **The picker loads up to 100 configurations per list**; there is no search
  or paging in the UI yet (the API supports paging).
- **Only size and colour by numeric fields**: no categorical (unique value)
  colouring, opacity, or marker shapes yet.
- **No browser end-to-end tests**; the UI was verified manually (see §9) and
  its pure logic is unit-tested.
- **Large frontend bundle** (the ArcGIS SDK); the Docker build needs a larger
  Node heap (set in the Dockerfile).

---

## 7. Further improvements

In rough priority order:

1. **Real authentication** (OIDC / organisation SSO, or ArcGIS identity) and
   per-user or per-group sharing with an ACL table; enforce access with
   PostgreSQL row-level security as defence in depth (or Supabase).
2. **Revisions instead of edits**: keep records immutable, group them into a
   lineage, and let share links follow either a fixed revision or "latest".
3. **Unshare with tombstones**: links to withdrawn configurations show "no
   longer shared" rather than a bare 404.
4. **Richer symbology**: unique-value colours for text fields (e.g. `Condition`),
   class breaks, opacity, labels; bump `schema_version` and add an upgrader.
5. **Column options**: custom labels, widths, sorting and number formats in
   `tableConfig`.
6. **Multiple datasets**: move the registry to a table, add a dataset picker,
   and admin endpoints to manage defaults (one default is already enforced per
   dataset).
7. **Operations**: structured logging and request IDs, metrics, rate limiting,
   Redis for the field-metadata cache, and an async database driver if needed.
8. **Testing**: Playwright end-to-end tests for save, share and open-link flows;
   contract tests against the generated client.
9. **UX**: search and favourites in the picker, thumbnails, "what changed"
   diff against the source configuration, keyboard drag-and-drop for columns.

---

## 8. Changes to the starter app

| Change | Reason |
|---|---|
| Moved the app into `frontend/`; added `backend/`, `docs/`, CI, Docker | Full-stack repository layout. |
| Replaced the hard-coded `CONFIG` with configurations loaded from the API | Core requirement. |
| Replaced `configuration.ts` with `config/renderer.ts` (pure, unit-tested) and `map/applyConfiguration.ts` (ArcGIS) | Testable without a browser; clear split between logic and SDK code. |
| `UniqueValueRenderer` with no unique values → `SimpleRenderer` with visual variables | Same rendering, without the stray "others" legend entry; legend titles now use field aliases. |
| `configure()` was called in the table's `ref` callback on every render → applied in a `useEffect` when the draft, layer or table changes | Applies once per change; the draft is the single source of truth. |
| Added the side panel, user switcher, API client, hooks and styles | UI for the feature. |
| Added `openapi-fetch`, `openapi-typescript` and `vitest`; pinned pnpm via `packageManager` | Typed API client, contract generation, unit tests, reproducible installs. |
| Vite dev server proxies `/api` to the backend | Same-origin requests locally; no CORS setup. |

---

## 9. AI usage disclosure

I designed the architecture and made the technical decisions myself. I used
**Claude Code** (Claude Opus 5.5) as a coding assistant to discuss options,
generate code, tests and documentation drafts, and help check the app in a
browser. I reviewed and tested all of it manually.

- **Accepted:** supporting both SQLite (zero setup) and PostgreSQL. It turned
  out to need only a few lines of database-specific code, so I kept it.
- **Changed:** the assistant suggested a Node backend; I chose FastAPI for its
  built-in validation and OpenAPI docs, and generated the TypeScript types from
  that OpenAPI document instead.
- **Verified:** automated tests on both databases (44 backend, 20 frontend),
  linting and strict type checks, and manual end-to-end checks in the browser,
  which caught a stale-state bug that I then had fixed.
