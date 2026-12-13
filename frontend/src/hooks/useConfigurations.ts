/**
 * Configuration state for the app.
 *
 * - `saved`: the configuration last opened or saved (immutable on the server).
 * - `draft`: what is on screen. Edits change only the draft and preview live;
 *   `isDirty` compares it with `saved`.
 * - `mine` / `shared`: lists for the picker.
 *
 * Extension point: with more state or screens, this hook could move to a data
 * library such as TanStack Query (caching, retries) without changing components.
 */
import { useCallback, useEffect, useMemo, useState } from "react";
import {
  ApiError,
  configurationsApi,
  type ConfigurationBody,
  type ConfigurationRead,
  type ConfigurationSummary,
} from "../api/client";
import { readShareSlug, syncShareParam } from "../config/shareLink";
import { sameBody } from "../config/stops";

export type Notice = { kind: "error" | "info" | "success"; lines: string[] };

function toNotice(error: unknown): Notice {
  if (error instanceof ApiError) return { kind: "error", lines: error.messages };
  return { kind: "error", lines: [String(error)] };
}

export function useConfigurations(datasetId: string, userId: string) {
  const [saved, setSaved] = useState<ConfigurationRead | null>(null);
  const [draft, setDraft] = useState<ConfigurationBody | null>(null);
  const [mine, setMine] = useState<ConfigurationSummary[]>([]);
  const [shared, setShared] = useState<ConfigurationSummary[]>([]);
  const [notice, setNotice] = useState<Notice | null>(null);
  const [busy, setBusy] = useState(false);

  const open = useCallback((config: ConfigurationRead) => {
    setSaved(config);
    setDraft(config.config);
    syncShareParam(config.visibility === "private" || config.isDefault ? null : config.shareSlug);
  }, []);

  // First load: a share link wins; otherwise the default configuration.
  useEffect(() => {
    const slug = readShareSlug(window.location.search);
    let cancelled = false;
    (async () => {
      try {
        if (slug) {
          try {
            const config = await configurationsApi.getShared(slug);
            if (!cancelled) open(config);
            return;
          } catch (error) {
            if (!(error instanceof ApiError && error.status === 404)) throw error;
            if (!cancelled)
              setNotice({ kind: "info", lines: ["That share link was not found. Showing the default."] });
          }
        }
        const config = await configurationsApi.getDefault(datasetId);
        if (!cancelled) open(config);
      } catch (error) {
        if (!cancelled) setNotice(toNotice(error));
      }
    })();
    return () => {
      cancelled = true;
    };
  }, [datasetId, open]);

  const refreshLists = useCallback(async () => {
    try {
      const [minePage, publicPage] = await Promise.all([
        configurationsApi.list(datasetId, "mine"),
        configurationsApi.list(datasetId, "public"),
      ]);
      setMine(minePage.items);
      setShared(publicPage.items.filter((c) => c.ownerId !== userId));
    } catch (error) {
      setNotice(toNotice(error));
    }
  }, [datasetId, userId]);

  useEffect(() => {
    void refreshLists();
  }, [refreshLists]);

  const run = useCallback(async (action: () => Promise<void>) => {
    setBusy(true);
    try {
      await action();
    } catch (error) {
      setNotice(toNotice(error));
    } finally {
      setBusy(false);
    }
  }, []);

  const openById = useCallback(
    (id: string) =>
      run(async () => {
        open(await configurationsApi.get(id));
        setNotice(null);
      }),
    [open, run],
  );

  const saveAs = useCallback(
    (name: string, description: string) =>
      run(async () => {
        if (!draft) return;
        const created = await configurationsApi.create({
          name,
          description: description || null,
          datasetId,
          config: draft,
          sourceId: saved?.id ?? null,
        });
        open(created);
        await refreshLists();
        setNotice({ kind: "success", lines: [`Saved "${created.name}".`] });
      }),
    [datasetId, draft, open, refreshLists, run, saved?.id],
  );

  const publish = useCallback(
    (visibility: "unlisted" | "public") =>
      run(async () => {
        if (!saved) return;
        open(await configurationsApi.publish(saved.id, visibility));
        await refreshLists();
        setNotice({
          kind: "success",
          lines: [visibility === "public" ? "Published to everyone." : "Share link created."],
        });
      }),
    [open, refreshLists, run, saved],
  );

  const resetDraft = useCallback(() => {
    if (saved) setDraft(saved.config);
  }, [saved]);

  const isDirty = useMemo(
    () => Boolean(saved && draft && !sameBody(saved.config, draft)),
    [saved, draft],
  );

  return {
    saved,
    draft,
    setDraft,
    isDirty,
    mine,
    shared,
    notice,
    setNotice,
    busy,
    openById,
    saveAs,
    publish,
    resetDraft,
  };
}
