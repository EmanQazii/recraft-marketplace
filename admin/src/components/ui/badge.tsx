import { cn } from "@/lib/cn";
import { label } from "@/lib/format";

export type Tone = "neutral" | "waiting" | "positive" | "negative" | "info" | "accent" | "muted";

const tones: Record<Tone, string> = {
  neutral: "bg-neutral-soft text-text",
  waiting: "bg-warning-soft text-warning",
  positive: "bg-success-soft text-success",
  negative: "bg-danger-soft text-danger",
  info: "bg-info-soft text-info",
  accent: "bg-accent-soft text-accent",
  muted: "bg-surface-2 text-muted",
};

/**
 * Status colours for every status the backend sends. Waiting for an admin = ochre,
 * good = green, refused or stopped = red, in progress = blue, finished or archived = grey.
 */
const STATUS_TONE: Record<string, Tone> = {
  pending: "waiting",
  pending_review: "waiting",
  placed: "waiting",
  fee_revised: "waiting",
  requested: "waiting",
  open: "waiting",
  draft: "muted",
  approved: "positive",
  active: "positive",
  published: "positive",
  delivered: "positive",
  completed: "positive",
  accepted: "positive",
  resolved: "positive",
  actioned: "positive",
  verified: "positive",
  quoted: "info",
  confirmed: "info",
  arranged: "info",
  in_transit: "info",
  out_for_delivery: "info",
  ready: "info",
  materials_pending: "info",
  in_progress: "info",
  reviewed: "info",
  rejected: "negative",
  suspended: "negative",
  removed: "negative",
  disputed: "negative",
  deactivated: "negative",
  hidden: "negative",
  cancelled: "muted",
  expired: "muted",
  closed: "muted",
  archived: "muted",
  sold_out: "muted",
  dismissed: "muted",
  settled: "accent",
  declined: "muted",
  superseded: "muted",
};

export function Badge({ tone = "neutral", className, children }: { tone?: Tone; className?: string; children: React.ReactNode }) {
  return (
    <span className={cn("inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium whitespace-nowrap", tones[tone], className)}>
      {children}
    </span>
  );
}

export function StatusBadge({ status, className }: { status: string | null | undefined; className?: string }) {
  if (!status) return <Badge tone="muted">—</Badge>;
  return (
    <Badge tone={STATUS_TONE[status] ?? "neutral"} className={className}>
      {label(status)}
    </Badge>
  );
}
