# Architecture

All diagrams are Mermaid and render on GitHub.

## 1. Starting point (the starter app)

A frontend-only React app with one configuration written into the code.

```mermaid
flowchart LR
  subgraph Browser["Browser: React + Vite (frontend only)"]
    A["App.tsx<br/>hard-coded CONFIG"] --> B["configure()<br/>configuration.ts"]
    B --> C["ArcGIS map, legend,<br/>feature table"]
  end
  C -- "HTTPS: features, tiles" --> D[("ArcGIS Online<br/>Landscape Trees FeatureServer")]
```

## 2. Solution: system context and components

```mermaid
flowchart TB
  subgraph Browser["Browser: React + Vite (frontend/)"]
    Panel["Config panel<br/>pick, edit, save, share"]
    Hooks["useConfigurations<br/>saved vs draft state"]
    Client["API client<br/>types generated from OpenAPI"]
    Apply["applyConfiguration()<br/>renderer + table template"]
    Map["ArcGIS map, legend, table"]
    Panel --> Hooks --> Client
    Hooks --> Apply --> Map
  end

  subgraph API["FastAPI (backend/)"]
    Routes["Routes<br/>Pydantic validation, problem+json"]
    Service["ConfigurationService<br/>access + sharing rules"]
    Repo["ConfigurationRepository<br/>SQLAlchemy"]
    Catalog["FieldCatalog<br/>dataset field metadata (cached)"]
    Routes --> Service --> Repo
    Service --> Catalog
  end

  DB[("SQLite (default)<br/>or PostgreSQL")]
  AGO[("ArcGIS Online<br/>FeatureServer")]

  Client -- "REST/JSON /api/v1" --> Routes
  Repo --> DB
  Map -- "features, statistics" --> AGO
  Catalog -- "layer metadata ?f=json" --> AGO
```

**Responsibilities**

| Component | Owns | Does not own |
|---|---|---|
| Config panel and components | Editing UI, client-side checks for fast feedback | Business rules |
| `useConfigurations` | The saved configuration, the draft, lists, notices | HTTP details |
| API client | Typed HTTP calls, identity header, error mapping | State |
| `applyConfiguration` / `buildRendererSpec` | Turning a configuration into ArcGIS objects | Persistence |
| Routes | HTTP: parsing, status codes, OpenAPI docs | Rules |
| `ConfigurationService` | Who may read, create and share what; field checks | SQL |
| `ConfigurationRepository` | All queries | Rules |
| `FieldCatalog` | Dataset field metadata, cached | |

The tree data never passes through the backend. The browser loads features
straight from ArcGIS Online, and the backend only stores how to display them.

### Deployment (docker compose)

```mermaid
flowchart LR
  User((User)) -->|":8080"| Nginx["frontend container<br/>nginx: static app + /api proxy"]
  Nginx -->|"/api/*"| Backend["backend container<br/>alembic upgrade, then uvicorn"]
  Backend --> PG[("db container<br/>PostgreSQL 17")]
  User -->|"tiles, features"| AGO[("ArcGIS Online")]
```

Locally without Docker, Vite's dev server plays the part of nginx: it proxies
`/api` to `uvicorn` on port 8000, and the backend uses a SQLite file.

## 3. Key flows

### Start-up: apply the default, or a shared link

```mermaid
sequenceDiagram
  participant B as Browser
  participant API as FastAPI
  participant DB as Database
  participant AGO as ArcGIS Online
  B->>AGO: Load layer (features, fields)
  alt URL has ?share=slug
    B->>API: GET /api/v1/shared/{slug}
    API->>DB: find by share_slug (unlisted or public)
    API-->>B: 200 ConfigurationRead (404 → fall back to default)
  else no link
    B->>API: GET /api/v1/configurations/default?datasetId=landscape-trees
    API->>DB: WHERE dataset_id = ? AND is_default
    API-->>B: 200 ConfigurationRead
  end
  B->>B: draft = config → applyConfiguration(layer, table)
  B->>API: GET /configurations?scope=mine and ?scope=public (picker lists)
```

### Create and save a custom configuration

```mermaid
sequenceDiagram
  participant U as User
  participant B as Browser
  participant API as FastAPI
  participant Cat as FieldCatalog
  participant DB as Database
  U->>B: Edit size/colour/columns
  B->>B: Update draft, preview on map ("Unsaved changes")
  opt Suggest from data
    B->>B: Query min + 95th percentile from ArcGIS
  end
  U->>B: Enter name, Save
  B->>API: POST /api/v1/configurations (X-User-Id, body, sourceId)
  API->>API: Pydantic: shape, ascending stops, hex colours, unique columns
  API->>Cat: Fields for dataset (cached; fail open if unreachable)
  API->>API: Fields exist? size/colour fields numeric?
  API->>DB: INSERT (private, schema_version = 1)
  API-->>B: 201 Created, Location header
  B->>B: saved = draft; refresh "My configurations"
```

### Share and open someone else's configuration

```mermaid
sequenceDiagram
  participant A as Alice (owner)
  participant API as FastAPI
  participant DB as Database
  participant Bob as Bob
  A->>API: POST /configurations/{id}/publish {visibility: "unlisted"}
  API->>API: Owner? Widening only? (else 403 / 409)
  API->>DB: visibility = unlisted, share_slug = random 72-bit token
  API-->>A: 200 (shareSlug) → app shows ?share=slug link
  A-->>Bob: Sends link
  Bob->>API: GET /shared/{slug}
  API-->>Bob: 200 (read-only snapshot)
  Bob->>API: POST /configurations {..., sourceId: id} (save a copy)
  A->>API: POST /configurations/{id}/publish {visibility: "public"}
  Note over API,DB: Same slug kept, so old links still work. Now listed in scope=public.
```

## 4. Data model

```mermaid
erDiagram
  CONFIGURATIONS ||--o{ CONFIGURATIONS : "source_id (copied from)"
  CONFIGURATIONS {
    uuid id PK
    string dataset_id "indexed with visibility"
    string name "1-100 chars"
    string description "optional, up to 500"
    string owner_id "NULL for system configs; indexed"
    string visibility "private | unlisted | public (CHECK)"
    bool is_default "one per dataset (partial UNIQUE index)"
    string share_slug "UNIQUE, set on first share"
    int schema_version "version of body"
    json body "JSONB on PostgreSQL"
    uuid source_id FK "ON DELETE SET NULL"
    timestamptz created_at
    timestamptz published_at
  }
```

Constraints enforced by the database itself, on both engines:

- `CHECK visibility IN ('private','unlisted','public')`
- `CHECK NOT is_default OR visibility = 'public'`: the default is always visible.
- Partial unique index on `dataset_id WHERE is_default`: at most one default per dataset.
- `UNIQUE share_slug`.

`body` holds the configuration document in the starter's schema:

```json
{
  "symbolConfig": {
    "size":  { "field": "Height",    "stops": [{ "value": 0, "size": 3 }, { "value": 100, "size": 16 }] },
    "color": { "field": "C_Storage", "stops": [{ "value": 0, "color": "#f7fcb9" }, { "value": 4000, "color": "#006837" }] }
  },
  "tableConfig": { "columns": ["Tree_ID", "Cmn_Name", "Height"] }
}
```

## 5. Code layout

```
backend/
  app/
    main.py              app factory: settings, CORS, error handlers, routers
    settings.py          environment configuration
    routers/             HTTP layer (configurations, health, datasets)
    deps.py              session, current user, service wiring
    schemas.py           Pydantic models = API contract (OpenAPI source)
    service.py           business rules
    repository.py        all SQL
    models.py            SQLAlchemy table, constraints, indexes
    schema_versions.py   upgrades for stored documents
    field_catalog.py     dataset field metadata (ArcGIS, cached)
    datasets.py          registry of configurable datasets
    errors.py            domain errors → RFC 9457 problem details
  migrations/            Alembic (schema + seeded default)
  tests/                 API, validation, persistence (SQLite + PostgreSQL)
frontend/
  src/
    api/                 generated schema.d.ts + typed client
    config/              pure logic: renderer spec, columns, stops, share links (unit-tested)
    map/                 ArcGIS-specific code (apply config, field statistics)
    hooks/               state: configurations, simulated user
    components/          panel UI
  openapi.json           committed API contract (checked in CI)
```
