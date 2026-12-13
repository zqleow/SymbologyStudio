/**
 * Table column editing. A configuration stores only the visible columns, in
 * display order; every other field is hidden.
 */
import type { DatasetField } from "./fields";

export type ColumnRow = DatasetField & { visible: boolean };

/** Visible columns first (in configured order), then hidden fields (in layer order). */
export function toColumnRows(columns: string[], fields: DatasetField[]): ColumnRow[] {
  const byName = new Map(fields.map((f) => [f.name, f]));
  const visible = columns.map(
    (name): ColumnRow => ({ ...(byName.get(name) ?? { name, alias: name, numeric: false }), visible: true }),
  );
  const shown = new Set(columns);
  const hidden = fields.filter((f) => !shown.has(f.name)).map((f) => ({ ...f, visible: false }));
  return [...visible, ...hidden];
}

export function moveColumn(columns: string[], name: string, delta: -1 | 1): string[] {
  const index = columns.indexOf(name);
  const target = index + delta;
  if (index < 0 || target < 0 || target >= columns.length) return columns;
  const next = [...columns];
  [next[index], next[target]] = [next[target], next[index]];
  return next;
}

export function setColumnVisible(columns: string[], name: string, visible: boolean): string[] {
  if (visible) return columns.includes(name) ? columns : [...columns, name];
  return columns.filter((c) => c !== name);
}
