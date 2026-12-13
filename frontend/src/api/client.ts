/**
 * Typed client for the Configuration API.
 *
 * Types come from `schema.d.ts`, which is generated from the backend's OpenAPI
 * document (`pnpm sync:api`). CI regenerates it and fails if it differs, so the
 * frontend cannot silently drift from the API contract.
 */
import createClient, { type Middleware } from "openapi-fetch";
import type { components, paths } from "./schema";

type Schemas = components["schemas"];
export type ConfigurationRead = Schemas["ConfigurationRead"];
export type ConfigurationSummary = Schemas["ConfigurationSummary"];
export type ConfigurationCreate = Schemas["ConfigurationCreate"];
export type ConfigurationBody = Schemas["ConfigurationBody"];
export type SymbolConfig = Schemas["SymbolConfig"];
export type SizeStop = Schemas["SizeStop"];
export type ColorStop = Schemas["ColorStop"];
export type Visibility = Schemas["Visibility"];
export type ProblemDetail = Schemas["ProblemDetail"];

export class ApiError extends Error {
  readonly status: number;
  readonly problem?: ProblemDetail;

  constructor(status: number, problem?: ProblemDetail) {
    super(problem?.detail ?? problem?.title ?? `Request failed (HTTP ${status})`);
    this.status = status;
    this.problem = problem;
  }

  /** Human-readable lines, including per-field validation errors. */
  get messages(): string[] {
    const fieldErrors = (this.problem?.errors ?? []).map((e) => `${e.loc}: ${e.msg}`);
    return [this.message, ...fieldErrors];
  }
}

// Simulated identity: sent as X-User-Id. With real auth this middleware would
// attach a bearer token instead, and nothing else in the app would change.
let currentUserId: string | null = null;
export function setApiUser(userId: string | null): void {
  currentUserId = userId;
}

const identity: Middleware = {
  onRequest({ request }) {
    if (currentUserId) request.headers.set("X-User-Id", currentUserId);
    return request;
  },
};

// In development Vite proxies /api to the backend; in Docker nginx does.
const client = createClient<paths>({ baseUrl: import.meta.env.VITE_API_BASE_URL ?? "" });
client.use(identity);

async function unwrap<T>(
  request: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result;
  try {
    result = await request;
  } catch {
    throw new ApiError(0, {
      type: "about:blank",
      title: "Network error",
      status: 0,
      detail: "Cannot reach the API. Is the backend running?",
    });
  }
  const { data, error, response } = result;
  if (error !== undefined || data === undefined) {
    throw new ApiError(response.status, error as ProblemDetail | undefined);
  }
  return data;
}

export const configurationsApi = {
  getDefault: (datasetId: string) =>
    unwrap(client.GET("/api/v1/configurations/default", { params: { query: { datasetId } } })),

  get: (id: string) =>
    unwrap(client.GET("/api/v1/configurations/{config_id}", { params: { path: { config_id: id } } })),

  getShared: (slug: string) =>
    unwrap(client.GET("/api/v1/shared/{share_slug}", { params: { path: { share_slug: slug } } })),

  list: (datasetId: string, scope: "mine" | "public" | "all") =>
    unwrap(
      client.GET("/api/v1/configurations", {
        params: { query: { datasetId, scope, limit: 100 } },
      }),
    ),

  create: (body: ConfigurationCreate) => unwrap(client.POST("/api/v1/configurations", { body })),

  publish: (id: string, visibility: "unlisted" | "public") =>
    unwrap(
      client.POST("/api/v1/configurations/{config_id}/publish", {
        params: { path: { config_id: id } },
        body: { visibility },
      }),
    ),
};
