# 0001: Keep the Vite + React frontend; add a separate API

## Context
The starter is a Vite + React app using the ArcGIS Maps SDK web components. The
brief requires configurations to be "managed externally and retrieved by the
application through a backend API".

## Decision
Keep the frontend on Vite + React (moved into `frontend/`) and add an
independent HTTP API in `backend/`. The browser still loads tree features
directly from ArcGIS Online; the API stores only display configurations.

## Alternatives
- **Next.js (UI and API routes in one app).** One deployable, but the ArcGIS SDK
  is browser-only, so server rendering brings nothing and every map component
  would need `"use client"` / `ssr: false`. Swapping frameworks is also a large
  starter change that adds no value to the feature, and it blurs the API
  boundary this exercise is meant to show.
- **Proxy feature data through the backend.** Adds latency and load for no
  benefit: the data is public, and ArcGIS already handles querying and tiling.

## Consequences
- A clear contract between the two halves (OpenAPI), testable separately.
- Two processes to run locally (Vite proxies `/api`, so no CORS setup is needed).
- The backend can serve other clients (e.g. ArcGIS Experience Builder widgets,
  scripts) without changes.
