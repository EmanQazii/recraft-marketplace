/** Display formats shared by every screen: money is whole rupees, dates are local. */
const grouped = new Intl.NumberFormat("en-PK");

export function rs(amount: number | null | undefined): string {
  if (amount === null || amount === undefined) return "—";
  return `Rs ${grouped.format(amount)}`;
}

export function num(n: number | null | undefined, digits = 0): string {
  if (n === null || n === undefined) return "—";
  return n.toLocaleString("en-PK", { maximumFractionDigits: digits });
}

export function km(n: number | null | undefined): string {
  return n === null || n === undefined ? "—" : `${n < 10 ? n.toFixed(1) : Math.round(n)} km`;
}

export function mm(l?: number | null, w?: number | null, t?: number | null): string {
  const parts = [l, w, t].filter((x): x is number => typeof x === "number");
  return parts.length ? `${parts.join(" × ")} mm` : "—";
}

export function date(value: string | null | undefined): string {
  if (!value) return "—";
  return new Date(value).toLocaleDateString("en-GB", { day: "numeric", month: "short", year: "numeric" });
}

export function dateTime(value: string | null | undefined): string {
  if (!value) return "—";
  return new Date(value).toLocaleString("en-GB", {
    day: "numeric",
    month: "short",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

/** "3 min ago", "2 h ago", "5 days ago"; past dates only, future ones read "in 2 days". */
export function ago(value: string | null | undefined, now: Date = new Date()): string {
  if (!value) return "—";
  const diff = now.getTime() - new Date(value).getTime();
  const future = diff < 0;
  const s = Math.abs(diff) / 1000;
  const unit =
    s < 60 ? "just now" : s < 3600 ? `${Math.floor(s / 60)} min` : s < 86400 ? `${Math.floor(s / 3600)} h` : `${Math.floor(s / 86400)} ${Math.floor(s / 86400) === 1 ? "day" : "days"}`;
  if (unit === "just now") return unit;
  return future ? `in ${unit}` : `${unit} ago`;
}

/** snake_case or kebab-case to "Sentence case". */
export function label(value: string | null | undefined): string {
  if (!value) return "—";
  const s = value.replace(/[._-]+/g, " ").trim();
  return s.charAt(0).toUpperCase() + s.slice(1);
}
