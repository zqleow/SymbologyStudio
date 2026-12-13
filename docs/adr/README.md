# Architecture decision records

Short records of the decisions that shaped this solution: the context, what was
decided, the alternatives considered, and what follows from it.

| # | Decision | Status |
|---|---|---|
| [0001](0001-separate-frontend-and-api.md) | Keep the Vite + React frontend; add a separate API | Accepted |
| [0002](0002-fastapi-backend.md) | FastAPI (Python) for the backend | Accepted |
| [0003](0003-database.md) | SQLite by default, PostgreSQL supported, via SQLAlchemy + Alembic | Accepted |
| [0004](0004-simulated-identity.md) | Simulated identity with an `X-User-Id` header | Accepted |
| [0005](0005-sharing-model.md) | Sharing: private / unlisted / public, immutable configurations | Accepted |
| [0006](0006-api-contract.md) | Pydantic as the API contract; generated TS types; problem details | Accepted |
