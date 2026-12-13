/** Share links look like `https://host/?share=<slug>`. */
const PARAM = "share";

export function readShareSlug(search: string): string | null {
  const slug = new URLSearchParams(search).get(PARAM);
  return slug && /^[A-Za-z0-9_-]{1,32}$/.test(slug) ? slug : null;
}

export function buildShareUrl(slug: string, current: string): string {
  const url = new URL(current);
  url.search = "";
  url.hash = "";
  url.searchParams.set(PARAM, slug);
  return url.toString();
}

/** Keep the address bar in step with the open configuration, without a reload. */
export function syncShareParam(slug: string | null): void {
  const url = new URL(window.location.href);
  if (slug) url.searchParams.set(PARAM, slug);
  else url.searchParams.delete(PARAM);
  window.history.replaceState(null, "", url);
}
