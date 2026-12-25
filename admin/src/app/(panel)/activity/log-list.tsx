"use client";

import Link from "next/link";

import { Skeleton } from "@/components/ui/states";
import type { AdminLog } from "@/lib/api/types";
import { ago, dateTime, label } from "@/lib/format";

/** Where a log row's entity lives in the panel, when it has a page. */
export function entityHref(type: string, id: number | null | undefined): string | null {
  if (!id) return null;
  const map: Record<string, string> = {
    listing: `/listings/${id}`,
    product: `/products/${id}`,
    portfolio_item: `/portfolio/${id}`,
    template: `/templates/${id}`,
    user: `/users/${id}`,
    seller_profile: `/approvals/seller/${id}`,
    craftsman_profile: `/approvals/craftsman/${id}`,
    dispute: `/disputes/${id}`,
    order: `/orders/${id}`,
    transport: `/transport/${id}`,
    review: `/reviews/${id}`,
    report: `/reports/${id}`,
    job: `/jobs/${id}`,
  };
  return map[type] ?? null;
}

export function LogList({ logs, loading }: { logs?: AdminLog[]; loading?: boolean }) {
  if (loading && !logs) return <div className="space-y-2 p-4">{[0, 1, 2].map((i) => <Skeleton key={i} className="h-10" />)}</div>;
  if (!logs?.length) return <p className="px-5 py-6 text-sm text-muted">No admin actions recorded.</p>;
  return (
    <ul className="divide-y divide-border">
      {logs.map((l) => {
        const href = entityHref(l.entity_type, l.entity_id);
        const target = `${label(l.entity_type)}${l.entity_id ? ` #${l.entity_id}` : ""}`;
        return (
          <li key={l.id} className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-start sm:gap-4 sm:px-5">
            <div className="min-w-0 flex-1">
              <p className="text-sm text-text">
                <span className="font-medium">{label(l.action)}</span> ·{" "}
                {href ? <Link href={href} className="text-primary hover:underline">{target}</Link> : target}
              </p>
              {l.note ? <p className="mt-0.5 text-sm text-muted">“{l.note}”</p> : null}
              <p className="mt-0.5 text-xs text-subtle">{l.admin_email}</p>
            </div>
            <time className="shrink-0 text-xs text-subtle" title={dateTime(l.created_at)}>{ago(l.created_at)}</time>
          </li>
        );
      })}
    </ul>
  );
}
