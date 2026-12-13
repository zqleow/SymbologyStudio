# Running, testing and demonstrating

## How it runs

There are two ways to run the app. They can run at the same time because they
use different ports.

| | Local (development) | Docker Compose (production-like) |
|---|---|---|
| Start | `uv run uvicorn …` + `pnpm dev` | `docker compose up --build` |
| App | <http://localhost:5173> | <http://localhost:8080> |
| API docs | <http://localhost:8000/docs> | <http://localhost:8080/docs> |
| Web server | Vite dev server (hot reload) | nginx serving the production build |
| `/api` routing | Vite proxies to `uvicorn` on :8000 | nginx proxies to the `backend` container |
| Database | SQLite file `backend/data/app.db` | PostgreSQL 17 container (volume `db-data`) |
| Migrations | Run automatically on API start-up | `alembic upgrade head` runs before `uvicorn` starts |

In both cases:

1. The browser loads the React app and asks ArcGIS Online for the tree layer.
2. The app calls `GET /api/v1/configurations/default` (or `/shared/{slug}` if
   the URL has `?share=…`) and applies the result to the map and table.
3. Edits change a local *draft* only. Saving and sharing call the API, which
   validates the request, applies the access rules and writes to the database.

### Start, stop, reset

```bash
# Local
cd backend && uv sync && uv run uvicorn app.main:create_app --factory --reload   # terminal 1
cd frontend && pnpm install && pnpm dev                                          # terminal 2
# Stop: Ctrl+C in each terminal. Reset data: delete backend/data/app.db and restart the API.
```

```bash
# Docker
docker compose up --build -d      # start in the background
docker compose logs -f backend    # follow API logs
docker compose down               # stop (keeps data)
docker compose down -v            # stop and delete the database volume (fresh start)
```

## How to test

| What | Command | What it covers |
|---|---|---|
| Backend tests (SQLite) | `cd backend && uv run pytest` | 44 tests: API behaviour, access rules, validation, DB constraints, migrations-vs-models drift |
| Backend tests (PostgreSQL) | see below | The same 44 tests against a real PostgreSQL |
| Backend lint/format/types | `uv run ruff check . && uv run ruff format --check . && uv run mypy` | Style, formatting, strict typing |
| Frontend unit tests | `cd frontend && pnpm test` | 20 tests: renderer, columns, stops, share links |
| Frontend types | `pnpm typecheck` | TypeScript against the generated API types |
| API contract | `pnpm sync:api && git diff --exit-code -- openapi.json src/api/schema.d.ts` | Frontend types match the backend |
| Production build | `pnpm build` | The app bundles |

PostgreSQL test run (uses a throwaway container):

```bash
docker run -d --rm --name pg-test -e POSTGRES_USER=app -e POSTGRES_PASSWORD=app \
  -e POSTGRES_DB=test -p 55432:5432 postgres:17-alpine
cd backend
TEST_DATABASE_URL=postgresql+psycopg://app:app@localhost:55432/test uv run pytest
docker stop pg-test
```

All of the above also runs in GitHub Actions on every push and pull request
(`.github/workflows/ci.yml`).

## Demo script (about 7 minutes)

Use the Docker stack (<http://localhost:8080>) to show the production-like
setup, or the local one. Start from a fresh database (`docker compose down -v`
then `up`) so the lists are empty.

### 1. Default configuration (requirement: predefined configuration)
- Open the app. Points are **sized by height** and **coloured by carbon
  storage**; the legend explains both. The table shows 8 chosen columns.
- Point out that this came from the API: open
  <http://localhost:8080/api/v1/configurations/default> in a new tab.

### 2. Symbology (requirement: size and/or colour)
- Under *Map symbology*, change *Vary size by* to `Width_NS`. Stops are
  suggested from the data (minimum to 95th percentile) and the map updates
  live; an **Unsaved changes** badge appears.
- Change the *Colour ramp* to `Heat`, or edit a stop value or colour.
- Untick *Vary colour by* to show size-only symbology, then tick it again.

### 3. Attribute table (requirement: order and/or visibility)
- Under *Table columns*, untick `Sci_Name` (hidden from the table), use ↑ to
  move `Height` up, and tick `Leaf_Area` (added at the end).
- Use the filter box to find fields quickly.

### 4. Save and reopen (requirement: custom configurations)
- Enter a name (e.g. "Carbon heat map") and **Save as new configuration**. It
  appears under *My configurations* (private).
- Pick the default from the dropdown, then pick your saved one again: it reopens
  exactly as saved.
- Optional: make a stop list descend (e.g. first value larger than the second)
  and show that Save is blocked with a clear message.

### 5. Share (requirement: sharing)
- **Create share link**: the configuration becomes *unlisted* and the address
  bar shows `?share=…`. Copy the link.
- Switch *Signed in as* to `bob` and open the link: bob sees alice's
  configuration under *Opened from a link* ("Shared by alice"), but it is **not**
  in his lists.
- Switch back to `alice` and **Publish to everyone**. Switch to `bob` again: it
  is now listed under *Shared with everyone*.
- As bob, change something and save: bob now has his own copy (the API records
  which configuration it was based on).

### 6. API and engineering (evaluation criteria)
- Open <http://localhost:8080/docs>: generated, interactive API docs.
- Try `POST /api/v1/configurations` with `X-User-Id: alice` and a colour field
  of `Cmn_Name`. The response is a `422` problem detail explaining the field is
  not numeric (server-side validation against the dataset's metadata).
- Try publishing alice's configuration as `bob`: `403`. Try narrowing *public*
  back to *unlisted*: `409`.
- Walk through `docs/architecture.md` (diagrams) and `docs/adr/` (decisions).
- Show CI and the test commands above (SQLite + PostgreSQL).

## Troubleshooting

| Symptom | Fix |
|---|---|
| App shows "Cannot reach the API" | Start the backend (`uv run uvicorn …`) or check `docker compose ps`. |
| Port already in use | Another copy is running; stop it, or change the port (`pnpm dev --port …`, `uvicorn --port …` and `API_PROXY_TARGET`). |
| `uv` cannot find Python 3.15 | `uv self update`, then `uv python install 3.15`. |
| Docker build of the frontend runs out of memory | Give Docker more memory (the build already raises Node's heap to 4 GB). |
| Docker images fail with "exec format error" / "input/output error" | A broken Docker Desktop VM disk; restart or reset Docker Desktop. |
| Map is blank for a few seconds | Tiles and features are loading from ArcGIS Online (needs internet). |
