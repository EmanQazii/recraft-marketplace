/**
 * Formats and periods for the analytics reports. Units come from the backend
 * (count, rs, percent, hours, rating, kg, date, text); dates are Pakistan-time days.
 */
import { rs } from "@/lib/format";

export type Unit = "count" | "rs" | "percent" | "hours" | "rating" | "kg" | "date" | "text";

const one = new Intl.NumberFormat("en-PK", { maximumFractionDigits: 1 });

export function value(v: unknown, unit: Unit | string): string {
  if (v === null || v === undefined || v === "") return "—";
  if (unit === "text") return String(v);
  if (unit === "date") return day(String(v));
  const n = Number(v);
  if (unit === "rs") return rs(Math.round(n));
  if (unit === "percent") return `${one.format(n)}%`;
  if (unit === "hours") {
    if (n >= 48) return `${one.format(n / 24)} days`;
    if (n >= 1) return `${one.format(n)} h`;
    return n * 60 >= 1 ? `${Math.round(n * 60)} min` : "Under 1 min";
  }
  if (unit === "rating") return n.toFixed(2);
  if (unit === "kg") return `${one.format(n)} kg`;
  return one.format(n);
}

/** A short axis label: "1,200", "Rs 12k", "Rs 1.2M". */
export function axis(n: number, unit: string): string {
  const short = n >= 1_000_000 ? `${one.format(n / 1_000_000)}M` : n >= 10_000 ? `${one.format(n / 1000)}k` : one.format(n);
  return unit === "rs" ? `Rs ${short}` : unit === "percent" ? `${short}%` : short;
}

/** Change against the previous period, as a percent; null when there is nothing to compare. */
export function change(current: number | null | undefined, previous: number | null | undefined): number | null {
  if (current === null || current === undefined || !previous) return null;
  return Math.round(((current - previous) * 1000) / previous) / 10;
}

export function changeText(m: { value?: number | null; previous?: number | null; compared?: boolean; unit: string }): string {
  if (m.compared === false) return "Right now";
  if (m.previous === null || m.previous === undefined) return "No data in the previous period";
  if (m.value === m.previous) return "Same as the previous period";
  const pct = change(m.value, m.previous);
  if (pct === null) return `Previous period: ${value(m.previous, m.unit)}`;
  return `${pct > 0 ? "Up" : "Down"} ${Math.abs(pct)}% on ${value(m.previous, m.unit)}`;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

/** "26 Dec 2026" from "2026-12-26", without time-zone shifts. */
export function day(iso: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return `${d} ${MONTHS[m - 1]} ${y}`;
}

export function bucket(iso: string, interval: string): string {
  const [y, m, d] = iso.split("-").map(Number);
  return interval === "month" ? `${MONTHS[m - 1]} ${y}` : `${d} ${MONTHS[m - 1]}`;
}

export function periodText(start: string, end: string): string {
  return start === end ? day(start) : `${day(start)} to ${day(end)}`;
}

// ---------- periods ----------

export type Range = "7d" | "30d" | "90d" | "month" | "last_month" | "year" | "custom";

export const RANGES: { value: Range; label: string }[] = [
  { value: "7d", label: "7 days" },
  { value: "30d", label: "30 days" },
  { value: "90d", label: "90 days" },
  { value: "month", label: "This month" },
  { value: "last_month", label: "Last month" },
  { value: "year", label: "This year" },
  { value: "custom", label: "Custom" },
];

const iso = (d: Date) => d.toISOString().slice(0, 10);

/** Today's date in Pakistan (UTC+5 all year). */
export function todayPk(now: Date = new Date()): string {
  return iso(new Date(now.getTime() + 5 * 3600_000));
}

function shift(isoDay: string, days: number): string {
  const d = new Date(`${isoDay}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() + days);
  return iso(d);
}

/** The start and end (inclusive) for a preset, or null for custom. */
export function presetPeriod(range: Range, now: Date = new Date()): { start: string; end: string } | null {
  const today = todayPk(now);
  const [y, m] = today.split("-").map(Number);
  const first = (yy: number, mm: number) => `${yy}-${String(mm).padStart(2, "0")}-01`;
  switch (range) {
    case "7d":
      return { start: shift(today, -6), end: today };
    case "30d":
      return { start: shift(today, -29), end: today };
    case "90d":
      return { start: shift(today, -89), end: today };
    case "month":
      return { start: first(y, m), end: today };
    case "last_month": {
      const start = m === 1 ? first(y - 1, 12) : first(y, m - 1);
      return { start, end: shift(first(y, m), -1) };
    }
    case "year":
      return { start: first(y, 1), end: today };
    default:
      return null;
  }
}
