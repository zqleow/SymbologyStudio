import { describe, expect, it } from "vitest";
import type { ConfigurationBody } from "../api/client";
import {
  evenlySpaced,
  isStrictlyAscending,
  rampStops,
  roundNice,
  sameBody,
  suggestSizeStops,
  validateBody,
} from "./stops";

const body = (overrides: Partial<ConfigurationBody> = {}): ConfigurationBody => ({
  symbolConfig: { size: { field: "Height", stops: [{ value: 0, size: 4 }, { value: 100, size: 20 }] } },
  tableConfig: { columns: ["Height"] },
  ...overrides,
});

describe("roundNice", () => {
  it("rounds to two significant figures without float noise", () => {
    expect(roundNice(1234)).toBe(1200);
    expect(roundNice(0.3333)).toBe(0.33);
    expect(roundNice(0)).toBe(0);
  });
});

describe("evenlySpaced", () => {
  it("spreads values across the range", () => {
    expect(evenlySpaced(0, 100, 3)).toEqual([0, 50, 100]);
  });

  it("stays strictly ascending when rounding would merge values", () => {
    const values = evenlySpaced(1000, 1001, 3);
    expect(isStrictlyAscending(values)).toBe(true);
  });

  it("widens an empty range", () => {
    expect(isStrictlyAscending(evenlySpaced(5, 5, 2))).toBe(true);
  });
});

describe("suggestions", () => {
  it("suggests size stops from small to large", () => {
    expect(suggestSizeStops({ min: 1, max: 132 })).toEqual([
      { value: 1, size: 4 },
      { value: 130, size: 24 },
    ]);
  });

  it("spreads a colour ramp across the range", () => {
    expect(rampStops(["#000000", "#888888", "#ffffff"], { min: 0, max: 4000 })).toEqual([
      { value: 0, color: "#000000" },
      { value: 2000, color: "#888888" },
      { value: 4000, color: "#ffffff" },
    ]);
  });
});

describe("validateBody", () => {
  it("accepts a valid configuration", () => {
    expect(validateBody(body())).toEqual([]);
  });

  it("flags descending stops and an empty table", () => {
    const problems = validateBody(
      body({
        symbolConfig: { size: { field: "Height", stops: [{ value: 10, size: 4 }, { value: 5, size: 8 }] } },
        tableConfig: { columns: [] },
      }),
    );
    expect(problems).toHaveLength(2);
  });
});

describe("sameBody", () => {
  it("treats a missing variable and null as equal", () => {
    expect(sameBody(body({ symbolConfig: {} }), body({ symbolConfig: { size: null, color: null } }))).toBe(true);
  });

  it("notices column order changes", () => {
    expect(
      sameBody(body({ tableConfig: { columns: ["A", "B"] } }), body({ tableConfig: { columns: ["B", "A"] } })),
    ).toBe(false);
  });
});
