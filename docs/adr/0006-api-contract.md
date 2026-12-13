# 0006: Pydantic as the API contract; generated TypeScript types; problem details

## Context
The frontend and backend must agree on the configuration format. The starter
supplied a TypeScript type with no validation.

## Decision
- **Pydantic models in `backend/app/schemas.py` are the source of truth.**
  FastAPI publishes them as OpenAPI. `pnpm sync:api` writes
  `frontend/openapi.json` and generates `frontend/src/api/schema.d.ts`, which
  the typed client (`openapi-fetch`) uses.
- **CI regenerates both files and fails on any diff**, so the contract cannot
  drift silently.
- **JSON is camelCase**, matching the starter's configuration format.
- **Errors use RFC 9457 problem details** (`application/problem+json`), with an
  `errors` list of `{loc, msg}` for field-level validation, for both Pydantic
  and domain errors.
- **The API is versioned in the path** (`/api/v1`), and the stored **document
  is versioned separately** (`schema_version` plus upgrade functions in
  `app/schema_versions.py`), so the document can evolve without a breaking API
  change or a data migration.
- **Field names are checked against the dataset** on the server (exist; numeric
  for size/colour), using cached ArcGIS layer metadata. If that metadata cannot
  be loaded, saving proceeds without the check (fail open; see README).

## Consequences
- One place to change the contract; TypeScript catches breaking changes at
  build time.
- Clients get consistent, machine-readable errors.
- Fail-open field validation favours availability; a stricter deployment can
  set `FIELD_VALIDATION=false` or change the policy to fail closed.
