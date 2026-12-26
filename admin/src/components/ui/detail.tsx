import { cn } from "@/lib/cn";
import { Card } from "./card";
import { ErrorState, Skeleton } from "./states";

/**
 * Two columns from 1024 px (main + side), one column below. sideFirst puts the side column
 * on top on phones, for pages where the side holds the work to do.
 */
export function DetailGrid({ main, side, className, sideFirst }: { main: React.ReactNode; side: React.ReactNode; className?: string; sideFirst?: boolean }) {
  return (
    <div className={cn("grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1fr)_360px]", className)}>
      <div className="min-w-0 space-y-4">{main}</div>
      <aside className={cn("space-y-4 lg:sticky lg:top-20 lg:self-start", sideFirst && "order-first lg:order-none")}>{side}</aside>
    </div>
  );
}

export function DetailLoading({ error, onRetry }: { error?: unknown; onRetry?: () => void }) {
  if (error) {
    return (
      <Card>
        <ErrorState error={error} onRetry={onRetry} />
      </Card>
    );
  }
  return (
    <div className="space-y-4">
      <div className="h-9 w-64 animate-pulse rounded-[var(--radius-panel)] bg-ink-line" />
      <div className="grid gap-4 lg:grid-cols-[1fr_360px]">
        <Skeleton className="h-80 bg-surface" />
        <Skeleton className="h-60 bg-surface" />
      </div>
    </div>
  );
}

/** A short note in a tinted box (rejection reasons, what is missing). */
export function Notice({ tone = "warning", title, children }: { tone?: "warning" | "danger" | "info"; title?: string; children: React.ReactNode }) {
  const styles = {
    warning: "bg-warning-deep",
    danger: "bg-danger-deep",
    info: "bg-info-deep",
  }[tone];
  return (
    <div className={cn("rounded-[var(--radius-panel)] px-4 py-3.5 text-sm text-text", styles)}>
      {title ? <p className={cn("mb-1 font-medium", { warning: "text-warning", danger: "text-danger", info: "text-info" }[tone])}>{title}</p> : null}
      <div className="text-text/85">{children}</div>
    </div>
  );
}
