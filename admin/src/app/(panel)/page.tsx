"use client";

import { CheckCircle2, ChevronRight } from "lucide-react";
import Link from "next/link";

import { StatusBadge, statusTone, TONE_FILL } from "@/components/ui/badge";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { ErrorState, Skeleton } from "@/components/ui/states";
import type { Overview } from "@/lib/api/types";
import { cn } from "@/lib/cn";
import { ago, num } from "@/lib/format";
import { useApi } from "@/lib/hooks/use-api";

const QUEUES: { key: keyof Overview["queues"]; label: string; href: string; hint: string }[] = [
  { key: "seller_approvals", label: "Seller approvals", href: "/approvals?kind=seller", hint: "Profiles waiting for review" },
  { key: "craftsman_approvals", label: "Craftsman approvals", href: "/approvals?kind=craftsman", hint: "Profiles waiting for review" },
  { key: "listings", label: "Material listings", href: "/listings", hint: "Submitted for review" },
  { key: "products", label: "Products", href: "/products", hint: "Submitted for review" },
  { key: "portfolio_items", label: "Portfolio items", href: "/portfolio", hint: "Photos of past work" },
  { key: "disputes", label: "Open disputes", href: "/disputes", hint: "Orders and jobs" },
  { key: "reports", label: "Open reports", href: "/reports", hint: "Flagged by users" },
  { key: "transport", label: "Transport to arrange", href: "/transport", hint: "Platform-arranged deliveries" },
];

export default function DashboardPage() {
  const { data, error, refetch } = useApi<Overview>("/admin/overview", undefined, { refetchInterval: 60_000 });

  if (error) {
    return (
      <Card>
        <ErrorState error={error} onRetry={() => refetch()} />
      </Card>
    );
  }
  const waiting = data ? QUEUES.filter((q) => data.queues[q.key] > 0) : [];
  const clear = data ? QUEUES.filter((q) => !data.queues[q.key]) : [];
  const total = waiting.reduce((a, q) => a + (data?.queues[q.key] ?? 0), 0);

  return (
    <>
      <PageHeader
        title="Dashboard"
        description={data ? (total ? `${total} ${total === 1 ? "item is" : "items are"} waiting for you.` : undefined) : "Loading the queues…"}
        meta={data ? <span className="text-[13px]">Updated {ago(data.generated_at)}</span> : null}
      />

      {!data ? (
        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {Array.from({ length: 4 }).map((_, i) => (
            <Skeleton key={i} className="h-36 bg-surface" />
          ))}
        </div>
      ) : (
        <section aria-labelledby="needs-you">
          <h2 id="needs-you" className="sr-only">
            Needs you
          </h2>
          {waiting.length ? (
            <ul className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
              {waiting.map((q) => (
                <li key={q.key}>
                  <Link
                    href={q.href}
                    className="group flex h-full flex-col rounded-[var(--radius-card)] bg-primary p-5 text-on-primary shadow-card transition-colors hover:bg-primary-hover focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ink"
                  >
                    <span className="font-display text-[44px] leading-none tabular-nums [font-stretch:125%]">{num(data.queues[q.key])}</span>
                    <span className="mt-3 font-medium">{q.label}</span>
                    <span className="text-sm text-on-primary/75">{q.hint}</span>
                    <span className="mt-4 inline-flex items-center gap-1 text-sm font-semibold">
                      Review
                      <ChevronRight className="size-4 transition-transform group-hover:translate-x-0.5" aria-hidden />
                    </span>
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <Card className="flex items-center gap-4 p-5">
              <span className="grid size-11 shrink-0 place-items-center rounded-2xl bg-success-fill text-on-fill">
                <CheckCircle2 className="size-5" aria-hidden />
              </span>
              <div>
                <p className="font-display text-base">Nothing is waiting for you</p>
                <p className="text-sm text-muted">New approvals, disputes, reports and transport requests show up here.</p>
              </div>
            </Card>
          )}

          {waiting.length && clear.length ? (
            <div className="mt-4 flex flex-wrap items-center gap-2">
              <span className="mr-1 text-sm text-ink-muted">Nothing waiting in</span>
              {clear.map((q) => (
                <Link key={q.key} href={q.href} className="rounded-full bg-ink-line px-3 py-1 text-[13px] text-ink transition-colors hover:bg-surface hover:text-text">
                  {q.label}
                </Link>
              ))}
            </div>
          ) : null}
        </section>
      )}

      {data ? (
        <div className="mt-8 grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Card>
            <CardHeader title="Users" subtitle={`${num(data.users.new_last_7_days)} joined in the last 7 days`} />
            <CardBody>
              <dl className="grid grid-cols-3 gap-2">
                <Stat label="Total" value={data.users.total} />
                <Stat label="Active" value={data.users.active} />
                <Stat label="Deactivated" value={data.users.deactivated} />
              </dl>
              <Breakdown title="Sellers" counts={data.users.sellers as Record<string, number>} href="/approvals?kind=seller&status=" />
              <Breakdown title="Craftsmen" counts={data.users.craftsmen as Record<string, number>} href="/approvals?kind=craftsman&status=" />
            </CardBody>
          </Card>
          <Card>
            <CardHeader title="Orders" subtitle="Material and product orders by status" />
            <CardBody>
              <Breakdown counts={data.orders_by_status as Record<string, number>} href="/orders?status=" empty="No orders yet." />
            </CardBody>
          </Card>
          <Card>
            <CardHeader
              title="Commission work"
              subtitle={
                <Link href="/requests?visibility=open&status=open" className="text-primary hover:underline">
                  {num(data.public_jobs_open ?? 0)} public job{data.public_jobs_open === 1 ? "" : "s"} on the board
                </Link>
              }
            />
            <CardBody>
              <Breakdown title="Requests" counts={data.requests_by_status as Record<string, number>} href="/requests?status=" />
              <Breakdown title="Jobs" counts={data.jobs_by_status as Record<string, number>} href="/jobs?status=" />
            </CardBody>
          </Card>
          <Card className="lg:col-span-3">
            <CardHeader title="Catalogue" subtitle="What sellers and craftsmen have listed" />
            <CardBody className="grid gap-x-10 gap-y-6 sm:grid-cols-2">
              <Breakdown title="Material listings" counts={data.listings_by_status as Record<string, number>} href="/listings?status=" />
              <Breakdown title="Products" counts={data.products_by_status as Record<string, number>} href="/products?status=" />
            </CardBody>
          </Card>
        </div>
      ) : null}
    </>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="rounded-[var(--radius-panel)] bg-surface-2 px-3 py-2.5">
      <dt className="text-[13px] text-subtle">{label}</dt>
      <dd className="font-display text-2xl tabular-nums">{num(value)}</dd>
    </div>
  );
}

/** Counts by status as bars in the status colour; each row links to the filtered list. */
function Breakdown({ title, counts, href, empty = "Nothing yet." }: { title?: string; counts: Record<string, number>; href?: string; empty?: string }) {
  const entries = Object.entries(counts ?? {})
    .filter(([, n]) => n > 0)
    .sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, n]) => n));
  return (
    <div className="mt-6 first:mt-0">
      {title ? <p className="mb-2.5 text-sm font-medium text-muted">{title}</p> : null}
      {entries.length === 0 ? (
        <p className="text-sm text-subtle">{empty}</p>
      ) : (
        <ul className="space-y-1">
          {entries.map(([status, n]) => {
            const row = (
              <>
                <div className="flex items-center justify-between gap-2">
                  <StatusBadge status={status} />
                  <span className="text-sm font-medium tabular-nums">{num(n)}</span>
                </div>
                <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-field">
                  <div className={cn("h-full rounded-full", TONE_FILL[statusTone(status)])} style={{ width: `${(n / max) * 100}%` }} />
                </div>
              </>
            );
            return (
              <li key={status}>
                {href ? (
                  <Link href={`${href}${status}`} className="-mx-2 block rounded-[10px] px-2 py-1.5 transition-colors hover:bg-surface-2">
                    {row}
                  </Link>
                ) : (
                  <div className="py-1.5">{row}</div>
                )}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
