import type { ConfigurationRead, ConfigurationSummary } from "../api/client";

type Props = {
  saved: ConfigurationRead | null;
  mine: ConfigurationSummary[];
  shared: ConfigurationSummary[];
  isDirty: boolean;
  disabled: boolean;
  onOpen: (id: string) => void;
};

const VISIBILITY_LABEL = { private: "private", unlisted: "link only", public: "public" } as const;

export function ConfigPicker({ saved, mine, shared, isDirty, disabled, onOpen }: Props) {
  const listed = new Set([...mine, ...shared].map((c) => c.id));
  const openedFromLink = saved && !listed.has(saved.id) ? saved : null;

  return (
    <select
      aria-label="Open a configuration"
      value={saved?.id ?? ""}
      disabled={disabled}
      onChange={(e) => {
        if (isDirty && !window.confirm("Discard your unsaved changes?")) return;
        onOpen(e.target.value);
      }}
    >
      {!saved && <option value="">Loading…</option>}
      {openedFromLink && (
        <optgroup label="Opened from a link">
          <option value={openedFromLink.id}>{openedFromLink.name}</option>
        </optgroup>
      )}
      <optgroup label="Shared with everyone">
        {shared.map((c) => (
          <option key={c.id} value={c.id}>
            {c.isDefault ? `★ ${c.name} (default)` : `${c.name} — by ${c.ownerId}`}
          </option>
        ))}
      </optgroup>
      <optgroup label="My configurations">
        {mine.length === 0 && (
          <option disabled value="__none">
            Nothing saved yet
          </option>
        )}
        {mine.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name} ({VISIBILITY_LABEL[c.visibility]})
          </option>
        ))}
      </optgroup>
    </select>
  );
}
