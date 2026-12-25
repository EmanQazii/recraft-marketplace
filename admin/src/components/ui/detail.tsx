import { cn } from "@/lib/cn";
import { ErrorState, Skeleton } from "./states";

/** Two columns from 1024 px (main + side), one column below. */
export function DetailGrid({ main, side, className }: { main: React.ReactNode; side: React.ReactNode; className?: string }) {
  return (
    <div className={cn("grid grid-cols-1 gap-4 lg:grid-cols-[minmax(0,1fr)_360px]", className)}>
      <div className="min-w-0 space-y-4">{main}</div>
      <aside className="space-y-4">{side}</aside>
    </div>
  );
}

export function DetailLoading({ error, onRetry }: { error?: unknown; onRetry?: () => void }) {
  if (error) return <ErrorState error={error} onRetry={onRetry} />;
  return (
    <div className="space-y-4">
      <Skeleton className="h-9 w-64" />
      <div className="grid gap-4 lg:grid-cols-[1fr_360px]">
        <Skeleton className="h-80" />
        <Skeleton className="h-60" />
      </div>
    </div>
  );
}

/** A short note in a tinted box (rejection reasons, what is missing). */
export function Notice({ tone = "warning", title, children }: { tone?: "warning" | "danger" | "info"; title?: string; children: React.ReactNode }) {
  const styles = {
    warning: "border-warning/30 bg-warning-soft text-text",
    danger: "border-danger/30 bg-danger-soft text-text",
    info: "border-info/30 bg-info-soft text-text",
  }[tone];
  return (
    <div className={cn("rounded-xl border px-4 py-3 text-sm", styles)}>
      {title ? <p className="mb-0.5 font-medium">{title}</p> : null}
      <div className="text-muted">{children}</div>
    </div>
  );
}
