/**
 * Pure translation from a configuration to ArcGIS renderer properties.
 *
 * Kept free of `@arcgis/core` imports so it can be unit-tested in Node. The
 * starter used a `UniqueValueRenderer` with no unique values, which behaves like
 * a simple renderer but adds a stray "others" entry to the legend; a
 * `SimpleRenderer` with visual variables expresses the same intent directly.
 *
 * Extension point: new symbology options (e.g. colour by category, opacity,
 * marker shape) become new optional properties on `SymbolConfig` (with a
 * schema-version bump on the server) and new branches here.
 */
import type { SymbolConfig } from "../api/client";

export const BASE_SYMBOL = {
  type: "simple-marker",
  color: "#2b8a3e",
  size: 6,
  outline: { color: "#ffffff", width: 0.5 },
} as const;

export type VisualVariableSpec =
  | {
      type: "size";
      field: string;
      stops: { value: number; size: number }[];
      legendOptions: { title: string };
    }
  | {
      type: "color";
      field: string;
      stops: { value: number; color: string }[];
      legendOptions: { title: string };
    };

export type RendererSpec = {
  type: "simple";
  symbol: typeof BASE_SYMBOL;
  label: string;
  visualVariables: VisualVariableSpec[];
};

export function buildRendererSpec(
  symbolConfig: SymbolConfig,
  labelFor: (field: string) => string = (f) => f,
): RendererSpec {
  const visualVariables: VisualVariableSpec[] = [];
  if (symbolConfig.size) {
    visualVariables.push({
      type: "size",
      field: symbolConfig.size.field,
      stops: symbolConfig.size.stops.map(({ value, size }) => ({ value, size })),
      legendOptions: { title: labelFor(symbolConfig.size.field) },
    });
  }
  if (symbolConfig.color) {
    visualVariables.push({
      type: "color",
      field: symbolConfig.color.field,
      stops: symbolConfig.color.stops.map(({ value, color }) => ({ value, color })),
      legendOptions: { title: labelFor(symbolConfig.color.field) },
    });
  }
  return { type: "simple", symbol: BASE_SYMBOL, label: "Tree", visualVariables };
}
