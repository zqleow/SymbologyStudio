/**
 * Helpers for editing size/colour stops: sensible suggestions from the data,
 * colour ramps, and client-side checks that mirror the server's rules (the
 * server remains the authority; these only give faster feedback).
 */
import type { ColorStop, ConfigurationBody, SizeStop } from "../api/client";

export type FieldRange = { min: number; max: number };

export const COLOR_RAMPS: Record<string, string[]> = {
  Greens: ["#f7fcb9", "#78c679", "#006837"],
  Viridis: ["#440154", "#21918c", "#fde725"],
  Heat: ["#ffffb2", "#fd8d3c", "#bd0026"],
  Blues: ["#eff3ff", "#6baed6", "#08519c"],
  Diverging: ["#d7191c", "#ffffbf", "#1a9641"],
};

export const SIZE_RANGE = { min: 4, max: 24 };

/** Round to 2 significant figures so suggested stops are easy to read. */
export function roundNice(value: number): number {
  if (!Number.isFinite(value)) return 0;
  return Number(value.toPrecision(2));
}

function spaced(min: number, max: number, count: number, round: (n: number) => number): number[] {
  const step = (max - min) / (count - 1);
  return Array.from({ length: count }, (_, i) => round(min + step * i));
}

/**
 * `count` ascending values from min to max, rounded to readable numbers when
 * that keeps them distinct. A zero-width range is widened so stops stay ascending.
 */
export function evenlySpaced(min: number, max: number, count: number): number[] {
  if (count < 2) return [min];
  const top = max > min ? max : min + 1;
  const nice = spaced(min, top, count, roundNice);
  return isStrictlyAscending(nice) ? nice : spaced(min, top, count, (n) => n);
}

export function suggestSizeStops(range: FieldRange): SizeStop[] {
  const [low, high] = evenlySpaced(range.min, range.max, 2);
  return [
    { value: low, size: SIZE_RANGE.min },
    { value: high, size: SIZE_RANGE.max },
  ];
}

export function rampStops(colors: string[], range: FieldRange): ColorStop[] {
  const values = evenlySpaced(range.min, range.max, colors.length);
  return colors.map((color, i) => ({ value: values[i], color }));
}

/** Current [first, last] stop values, used to re-apply a ramp over the same range. */
export function stopRange(stops: { value: number }[]): FieldRange {
  return { min: stops[0]?.value ?? 0, max: stops[stops.length - 1]?.value ?? 1 };
}

export function isStrictlyAscending(values: number[]): boolean {
  return values.every((v, i) => i === 0 || v > values[i - 1]);
}

/** Problems a user can fix before saving. Empty means the server should accept it. */
export function validateBody(body: ConfigurationBody): string[] {
  const problems: string[] = [];
  const { size, color } = body.symbolConfig;
  if (size) {
    if (size.stops.length < 2) problems.push("Size needs at least two stops.");
    if (!isStrictlyAscending(size.stops.map((s) => s.value)))
      problems.push("Size stop values must increase from top to bottom.");
    if (size.stops.some((s) => !(s.size > 0 && s.size <= 100)))
      problems.push("Sizes must be between 0 and 100.");
  }
  if (color) {
    if (color.stops.length < 2) problems.push("Colour needs at least two stops.");
    if (!isStrictlyAscending(color.stops.map((s) => s.value)))
      problems.push("Colour stop values must increase from top to bottom.");
  }
  if (body.tableConfig.columns.length === 0) problems.push("Show at least one table column.");
  return problems;
}

/** Structural equality that treats a missing variable and `null` the same. */
export function sameBody(a: ConfigurationBody, b: ConfigurationBody): boolean {
  const normalise = (body: ConfigurationBody) =>
    JSON.stringify({
      size: body.symbolConfig.size ?? null,
      color: body.symbolConfig.color ?? null,
      columns: body.tableConfig.columns,
    });
  return normalise(a) === normalise(b);
}
