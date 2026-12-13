/** Dataset field metadata, as read from the ArcGIS layer. */
export type DatasetField = {
  name: string;
  alias: string;
  numeric: boolean;
};

// Field types as reported by the ArcGIS Maps SDK (`layer.fields[i].type`).
const NUMERIC_TYPES = new Set([
  "oid",
  "small-integer",
  "integer",
  "big-integer",
  "long",
  "single",
  "double",
]);

const HIDDEN_TYPES = new Set(["geometry", "blob", "raster", "xml"]);

export function toDatasetFields(
  fields: ReadonlyArray<{ name: string; alias?: string | null; type: string }>,
): DatasetField[] {
  return fields
    .filter((f) => !HIDDEN_TYPES.has(f.type))
    .map((f) => ({ name: f.name, alias: f.alias || f.name, numeric: NUMERIC_TYPES.has(f.type) }));
}

export function aliasLookup(fields: DatasetField[]): (name: string) => string {
  const byName = new Map(fields.map((f) => [f.name, f.alias]));
  return (name) => byName.get(name) ?? name;
}
