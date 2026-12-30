import { describe, expect, it } from "vitest";
import { summary, type Report } from "./billing-data";

describe("OCI costs", () => {
  it("separates currencies and prior-year usage and preserves reported zero", () => {
    const report: Report = {
      day: "2026-01-02",
      errors: {},
      daily: [
        ["USD", "2026-01-02", "Compute", 0],
        ["USD", "2026-01-01", "Storage", 4],
        ["USD", "2025-12-31", "Compute", 7],
        ["EUR", "2026-01-01", "Compute", 500],
      ],
      monthly: [["USD", "2025-12", "Compute", 25]],
    };
    const data = summary(report, "USD");
    expect(data.year).toBe(4);
    expect(data.last).toBe(25);
    expect(data.week).toBe(11);
    expect(data.today).toBe(0);
    expect(data.estimate).toBeNull();
    expect(data.series(12, true).at(-2)?.value).toBe(25);
  });
  it("does not turn missing daily data into zero or an annual total", () => {
    const data = summary({
      day: "2026-05-05", errors: {daily: "denied"},
      monthly: [["USD", "2026-04", "Compute", 9]],
    }, "USD");
    expect(data.today).toBeNull();
    expect(data.year).toBeNull();
    expect(data.last).toBe(9);
  });
});
