import { describe, expect, it } from "vitest";
import { BASE_SYMBOL, buildRendererSpec } from "./renderer";

describe("buildRendererSpec", () => {
  it("uses a plain symbol when no visual variables are configured", () => {
    const spec = buildRendererSpec({});
    expect(spec.type).toBe("simple");
    expect(spec.symbol).toEqual(BASE_SYMBOL);
    expect(spec.visualVariables).toEqual([]);
  });

  it("maps size and colour to visual variables with legend titles", () => {
    const spec = buildRendererSpec(
      {
        size: { field: "Height", stops: [{ value: 0, size: 4 }, { value: 100, size: 20 }] },
        color: { field: "C_Storage", stops: [{ value: 0, color: "#ffffff" }, { value: 10, color: "#000000" }] },
      },
      (f) => (f === "Height" ? "Height (ft)" : f),
    );
    expect(spec.visualVariables).toEqual([
      {
        type: "size",
        field: "Height",
        stops: [{ value: 0, size: 4 }, { value: 100, size: 20 }],
        legendOptions: { title: "Height (ft)" },
      },
      {
        type: "color",
        field: "C_Storage",
        stops: [{ value: 0, color: "#ffffff" }, { value: 10, color: "#000000" }],
        legendOptions: { title: "C_Storage" },
      },
    ]);
  });

  it("treats null variables (as returned by the API) as absent", () => {
    expect(buildRendererSpec({ size: null, color: null }).visualVariables).toEqual([]);
  });
});
