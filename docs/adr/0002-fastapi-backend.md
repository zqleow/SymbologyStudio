# 0002: FastAPI (Python) for the backend

## Context
The API is small (a handful of endpoints) but is judged on API design, data
modelling and documentation. It must validate a nested JSON document.

## Decision
Use FastAPI with Pydantic v2 and SQLAlchemy 2.0, managed with `uv`.

## Alternatives
- **Node + TypeScript (Fastify/Express + zod).** One language end to end and
  shared types by import. Needs extra libraries for request validation and
  OpenAPI generation.
- **Supabase (generated REST + row-level security).** Strong fit for
  owner/visibility rules, but the API would be generated rather than designed,
  reviewers would need project keys or the Supabase CLI plus Docker, and it adds
  vendor lock-in for one table. Kept as a production option (see README).

## Consequences
- OpenAPI and interactive docs (`/docs`) come from the code, so documentation
  cannot drift from behaviour.
- Pydantic gives precise 422 errors (e.g. stops not ascending) with little code.
- Two toolchains (Python + Node). Mitigated by generating TS types from the
  OpenAPI document (ADR 0006), one-command Docker Compose, and pinned tool
  versions (`.python-version`, `packageManager`).
- Endpoints are synchronous (FastAPI runs them in a thread pool). That keeps the
  data layer simple; an async driver would only matter at much higher
  concurrency.
