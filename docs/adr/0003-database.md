# 0003: SQLite by default, PostgreSQL supported

## Context
Configurations are small JSON documents, but the API must filter them by owner,
visibility and dataset, guarantee exactly one default per dataset, and allow
concurrent saves. Reviewers should be able to run the project with minimal setup.

## Decision
- Use SQLAlchemy 2.0 and Alembic so the same models and migrations run on
  **SQLite** (default: zero setup, used by tests) and **PostgreSQL** (used by
  Docker Compose, and in production).
- Store queryable attributes as columns with constraints and indexes, and the
  display settings as one JSON document (`body`, `JSONB` on PostgreSQL) with a
  `schema_version`.
- Run the full test suite on both engines in CI.

Portability is handled in a few places only: `JSON().with_variant(JSONB)`,
SQLAlchemy's `Uuid` type, a `UTCDateTime` type (SQLite drops time zones),
partial unique indexes declared for both dialects, Alembic batch mode for
SQLite, and a naming convention so constraint names are identical.

## Alternatives
- **PostgreSQL only.** Best for production, but reviewers would need Docker even
  to run the tests.
- **A JSON file.** Simplest, but concurrent writes can overwrite each other and
  there is nothing to query or constrain.
- **MongoDB.** Natural for documents, but an extra server and weaker
  constraints, for no real gain at this size.
- **Normalising stops and columns into child tables.** They are never queried
  on their own and are always read and written whole; a versioned document is
  simpler and evolves more easily.

## Consequences
- No database to install for local runs and tests; the production-grade path is proven in CI.
- Rules such as "one default per dataset" and "the default is public" are
  enforced by the database, not just application code.
- If PostgreSQL-only features become useful (JSONB queries, full-text search,
  PostGIS), drop SQLite support at that point; the repository layer limits the
  change.
