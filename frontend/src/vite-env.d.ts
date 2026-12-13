/// <reference types="vite/client" />

interface ImportMetaEnv {
  /** Base URL of the API. Empty (default) means same origin, via the dev proxy or nginx. */
  readonly VITE_API_BASE_URL?: string;
}
