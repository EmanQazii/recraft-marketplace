import { describe, expect, it } from "vitest";

import { axis, bucket, change, changeText, presetPeriod, todayPk, value } from "./format";

describe("analytics format", () => {
  it("formats each unit", () => {
    expect(value(12500, "rs")).toBe("Rs 12,500");
    expect(value(33.333, "percent")).toBe("33.3%");
    expect(value(6, "hours")).toBe("6 h");
    expect(value(72, "hours")).toBe("3 days");
    expect(value(0.25, "hours")).toBe("15 min");
    expect(value(0, "hours")).toBe("Under 1 min");
    expect(value(4.5, "rating")).toBe("4.50");
    expect(value("2026-12-05", "date")).toBe("5 Dec 2026");
    expect(value(null, "count")).toBe("—");
    expect(axis(125000, "rs")).toBe("Rs 125k");
  });

  it("compares with the previous period", () => {
    expect(change(150, 100)).toBe(50);
    expect(change(5, 0)).toBeNull();
    expect(changeText({ value: 150, previous: 100, unit: "count" })).toBe("Up 50% on 100");
    expect(changeText({ value: 80, previous: 100, unit: "rs" })).toBe("Down 20% on Rs 100");
    expect(changeText({ value: 3, previous: 0, unit: "count" })).toBe("Previous period: 0");
    expect(changeText({ value: 3, previous: null, unit: "count", compared: false })).toBe("Right now");
    expect(changeText({ value: 3, previous: null, unit: "count" })).toBe("No data in the previous period");
  });

  it("works out periods in Pakistan time", () => {
    const now = new Date("2026-12-31T20:30:00Z"); // 1 Jan 2027, 01:30 in Pakistan
    expect(todayPk(now)).toBe("2027-01-01");
    expect(presetPeriod("7d", now)).toEqual({ start: "2026-12-26", end: "2027-01-01" });
    expect(presetPeriod("last_month", now)).toEqual({ start: "2026-12-01", end: "2026-12-31" });
    expect(presetPeriod("month", new Date("2026-03-15T00:00:00Z"))).toEqual({ start: "2026-03-01", end: "2026-03-15" });
    expect(presetPeriod("custom", now)).toBeNull();
    expect(bucket("2026-12-05", "day")).toBe("5 Dec");
    expect(bucket("2026-12-01", "month")).toBe("Dec 2026");
  });
});
