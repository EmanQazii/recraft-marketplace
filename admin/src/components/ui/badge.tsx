import { cn } from "@/lib/cn";
import { label } from "@/lib/format";

export type Tone = "neutral" | "waiting" | "positive" | "negative" | "info" | "accent" | "muted";

/** Solid chips: a filled colour with dark text, or raised olive with light text. */
const tones: Record<Tone, string> = {
  neutral: "bg-surface-3 text-text",
  waiting: "bg-warning-fill text-on-fill",
  positive: "bg-success-fill text-on-fill",
  negative: "bg-danger-fill text-on-danger",
  info: "bg-info-fill text-on-fill",
  accent: "bg-accent-fill text-on-fill",
  muted: "bg-surface-3 text-muted",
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
    <span className={cn("inline-flex h-6 items-center gap-1 rounded-full px-2.5 text-xs font-semibold whitespace-nowrap", tones[tone], className)}>
      {children}
    </span>
  );
}

/** The colour family of a status, for bars and dots that sit beside a badge. */
export function statusTone(status: string): Tone {
  return STATUS_TONE[status] ?? "neutral";
}

/** A solid fill per tone, for bars and dots. */
export const TONE_FILL: Record<Tone, string> = {
  neutral: "bg-surface-3",
  waiting: "bg-warning-fill",
  positive: "bg-success-fill",
  negative: "bg-danger-fill",
  info: "bg-info-fill",
  accent: "bg-accent-fill",
  muted: "bg-subtle/60",
};

export function StatusBadge({ status, className }: { status: string | null | undefined; className?: string }) {
  if (!status) return <Badge tone="muted">—</Badge>;
  return (
    <Badge tone={STATUS_TONE[status] ?? "neutral"} className={className}>
      {label(status)}
    </Badge>
  );
}
