import { describe, it, expect } from "vitest";
import { translate } from "./locale";

describe("optional Chinese panel labels", () => {
  it("retains counts and versions", () => {
    expect(translate("v1 • 12 entities across 3 device(s)")).toBe(
      "v1 • 3 台设备，共 12 个实体",
    );
    expect(translate("Attrs (4)")).toBe("属性 (4)");
  });
  it("leaves identifiers and instance names unchanged", () => {
    expect(translate("sensor.demo_cpu")).toBe("sensor.demo_cpu");
    expect(translate("Demo Instance State")).toBe("Demo Instance State");
  });
});
