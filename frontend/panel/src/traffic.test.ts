import { describe, expect, it } from "vitest";
import { periods, rates, total } from "./traffic";

describe("instance traffic", () => {
  const rows = [100, 160, 1, 31].map((value, i) => ({
    last_changed: new Date(i * 60000).toISOString(),
    state: String(value),
  }));

  it("excludes resets and apportions samples across a boundary", () => {
    expect(rates(rows).map((r) => r.state)).toEqual([
      "unknown",
      "1",
      "unknown",
      "0.5",
    ]);
    expect(total(rows, 30000, 180000).sum).toBe(60);
  });

  it("shows missing coverage for long gaps", () => {
    const gap = [
      rows[0],
      { ...rows[1], last_changed: new Date(1200000).toISOString() },
    ];
    expect(rates(gap)[1].state).toBe("unknown");
    const result = total(gap, 0, 1200000);
    expect(result.partial).toBe(true);
    expect(result.sum).toBeNaN();
  });

  it("uses local calendar days across daylight saving changes", () => {
    const [, [start, end]] = periods(
      Date.parse("2026-03-09T12:00Z"),
      "America/New_York",
    );
    expect(end - start).toBe(23 * 3600000);
  });
});
