import { describe, expect, it } from "vitest";
import { buildShareUrl, readShareSlug } from "./shareLink";

describe("share links", () => {
  it("round-trips a slug", () => {
    const url = buildShareUrl("abc_123-XY", "http://localhost:5173/?foo=1#bar");
    expect(url).toBe("http://localhost:5173/?share=abc_123-XY");
    expect(readShareSlug(new URL(url).search)).toBe("abc_123-XY");
  });

  it("ignores missing or malformed slugs", () => {
    expect(readShareSlug("")).toBeNull();
    expect(readShareSlug("?share=<script>")).toBeNull();
  });
});
