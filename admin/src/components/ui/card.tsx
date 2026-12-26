import { cn } from "@/lib/cn";

/** A solid olive card with light text. Everything inside uses the on-card colours. */
export function Card({ className, children }: { className?: string; children: React.ReactNode }) {
  return <section className={cn("rounded-[var(--radius-card)] bg-surface text-text shadow-card", className)}>{children}</section>;
}

export function CardHeader({ title, action, subtitle }: { title: React.ReactNode; subtitle?: React.ReactNode; action?: React.ReactNode }) {
  return (
    <header className="flex items-start justify-between gap-3 px-5 pt-5 pb-1 sm:px-6">
      <div className="min-w-0">
        <h2 className="font-display text-base text-text">{title}</h2>
        {subtitle ? <p className="mt-1 text-sm text-muted">{subtitle}</p> : null}
      </div>
      {action}
    </header>
  );
}

export function CardBody({ className, children }: { className?: string; children: React.ReactNode }) {
  return <div className={cn("px-5 py-4 sm:px-6 sm:pb-6", className)}>{children}</div>;
}

/** A raised block inside a card (a group of facts, an address, a formula). */
export function Panel({ className, children, title }: { className?: string; children: React.ReactNode; title?: React.ReactNode }) {
  return (
    <div className={cn("rounded-[var(--radius-panel)] bg-surface-2 px-4 py-3.5", className)}>
      {title ? <p className="mb-2 text-sm font-medium text-muted">{title}</p> : null}
      {children}
    </div>
  );
}

function isEmpty(v: React.ReactNode) {
  return v === null || v === undefined || v === false || v === "" || v === "—";
}

/**
 * Label / value rows on detail pages. Rows with no value are left out unless hideEmpty is
 * false, so a page doesn't fill up with dashes.
 */
export function KeyValue({
  items,
  columns = 2,
  hideEmpty = true,
}: {
  items: [React.ReactNode, React.ReactNode][];
  columns?: 1 | 2 | 3;
  hideEmpty?: boolean;
}) {
  const shown = hideEmpty ? items.filter(([, v]) => !isEmpty(v)) : items;
  if (!shown.length) return <p className="text-sm text-muted">Nothing recorded yet.</p>;
  const grid = columns === 1 ? "" : columns === 2 ? "sm:grid-cols-2" : "sm:grid-cols-2 lg:grid-cols-3";
  return (
    <dl className={cn("grid grid-cols-1 gap-x-8 gap-y-4", grid)}>
      {shown.map(([k, v], i) => (
        <div key={i} className="min-w-0">
          <dt className="text-[13px] text-subtle">{k}</dt>
          <dd className="mt-0.5 text-sm break-words text-text">{isEmpty(v) ? "—" : v}</dd>
        </div>
      ))}
    </dl>
  );
}
