import { describe, expect, it } from "vitest";

import { ago, km, label, mm, rs } from "./format";

describe("format", () => {
  it("writes whole rupees with grouping", () => {
    expect(rs(125000)).toBe("Rs 125,000");
    expect(rs(0)).toBe("Rs 0");
    expect(rs(null)).toBe("—");
  });

  it("writes distances and sizes", () => {
    expect(km(3.456)).toBe("3.5 km");
    expect(km(42.4)).toBe("42 km");
    expect(km(undefined)).toBe("—");
    expect(mm(1220, 600, 18)).toBe("1220 × 600 × 18 mm");
    expect(mm(null, null, null)).toBe("—");
  });

  it("turns codes into sentence case", () => {
    expect(label("pending_review")).toBe("Pending review");
    expect(label("listing_links.refresh")).toBe("Listing links refresh");
    expect(label("platform-arranged")).toBe("Platform arranged");
    expect(label(null)).toBe("—");
  });

  it("writes relative times both ways", () => {
    const now = new Date("2026-12-26T12:00:00Z");
    expect(ago("2026-12-26T11:59:30Z", now)).toBe("just now");
    expect(ago("2026-12-26T11:45:00Z", now)).toBe("15 min ago");
    expect(ago("2026-12-26T09:00:00Z", now)).toBe("3 h ago");
    expect(ago("2026-12-25T12:00:00Z", now)).toBe("1 day ago");
    expect(ago("2026-12-29T12:00:00Z", now)).toBe("in 3 days");
    expect(ago(null, now)).toBe("—");
  });
});
