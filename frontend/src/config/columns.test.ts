import { describe, expect, it } from "vitest";
import { moveColumn, setColumnVisible, toColumnRows } from "./columns";
import type { DatasetField } from "./fields";

const fields: DatasetField[] = [
  { name: "A", alias: "Alpha", numeric: false },
  { name: "B", alias: "Bravo", numeric: true },
  { name: "C", alias: "Charlie", numeric: true },
];

describe("toColumnRows", () => {
  it("lists visible columns in configured order, then hidden ones in layer order", () => {
    const rows = toColumnRows(["C", "A"], fields);
    expect(rows.map((r) => [r.name, r.visible])).toEqual([
      ["C", true],
      ["A", true],
      ["B", false],
    ]);
  });

  it("keeps configured columns the layer does not know about", () => {
    expect(toColumnRows(["Gone"], fields)[0]).toMatchObject({ name: "Gone", visible: true });
  });
});

describe("moveColumn", () => {
  it("swaps with the neighbour", () => {
    expect(moveColumn(["A", "B", "C"], "B", -1)).toEqual(["B", "A", "C"]);
    expect(moveColumn(["A", "B", "C"], "B", 1)).toEqual(["A", "C", "B"]);
  });

  it("ignores moves past either end", () => {
    const columns = ["A", "B"];
    expect(moveColumn(columns, "A", -1)).toBe(columns);
    expect(moveColumn(columns, "B", 1)).toBe(columns);
  });
});

describe("setColumnVisible", () => {
  it("appends newly shown columns and removes hidden ones", () => {
    expect(setColumnVisible(["A"], "C", true)).toEqual(["A", "C"]);
    expect(setColumnVisible(["A", "C"], "A", false)).toEqual(["C"]);
    expect(setColumnVisible(["A"], "A", true)).toEqual(["A"]);
  });
});
