"use client";

import { ArrowRight } from "lucide-react";
import Link from "next/link";

import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { PageHeader } from "@/components/ui/page-header";
import { ErrorState, Skeleton } from "@/components/ui/states";
import { StatusBadge } from "@/components/ui/badge";
import type { Overview } from "@/lib/api/types";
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
  const { data, error, refetch, isLoading } = useApi<Overview>("/admin/overview", undefined, { refetchInterval: 60_000 });

  if (error) return <ErrorState error={error} onRetry={() => refetch()} />;
  const waiting = data ? Object.values(data.queues).reduce((a, b) => a + b, 0) : 0;

  return (
    <>
      <PageHeader
        title="Dashboard"
        description={data ? (waiting ? `${waiting} ${waiting === 1 ? "item is" : "items are"} waiting for an admin.` : "Every queue is clear.") : "Loading the queues…"}
        meta={data ? <span className="text-xs text-subtle">Updated {ago(data.generated_at)}</span> : null}
      />

      <section aria-label="Queues" className="grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {QUEUES.map((q) => (
          <Link key={q.key} href={q.href} className="group rounded-[var(--radius-card)] border border-border bg-surface p-4 shadow-card transition-colors hover:border-primary">
            <div className="flex items-start justify-between">
              <p className="text-sm font-medium text-muted">{q.label}</p>
              <ArrowRight className="size-4 text-subtle transition-transform group-hover:translate-x-0.5 group-hover:text-primary" />
            </div>
            {isLoading || !data ? (
              <Skeleton className="mt-3 h-8 w-16" />
            ) : (
              <p className={`mt-2 font-display text-3xl ${data.queues[q.key] ? "text-accent" : "text-text"}`}>{num(data.queues[q.key])}</p>
            )}
            <p className="mt-1 text-xs text-subtle">{q.hint}</p>
          </Link>
        ))}
      </section>

      {data ? (
        <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-3">
          <Card>
            <CardHeader title="Users" subtitle={`${num(data.users.new_last_7_days)} joined in the last 7 days`} />
            <CardBody>
              <dl className="grid grid-cols-3 gap-3">
                <Stat label="Total" value={data.users.total} />
                <Stat label="Active" value={data.users.active} />
                <Stat label="Deactivated" value={data.users.deactivated} />
              </dl>
              <Breakdown title="Sellers" counts={data.users.sellers as Record<string, number>} />
              <Breakdown title="Craftsmen" counts={data.users.craftsmen as Record<string, number>} />
            </CardBody>
          </Card>
          <Card>
            <CardHeader title="Orders" />
            <CardBody>
              <Breakdown counts={data.orders_by_status as Record<string, number>} href="/orders?status=" />
            </CardBody>
          </Card>
          <Card>
            <CardHeader
              title="Commission work"
              action={
                <Link href="/requests?visibility=open&status=open" className="rounded-full bg-accent-soft px-2.5 py-0.5 text-xs font-medium text-accent hover:underline">
                  {data.public_jobs_open ?? 0} public job{data.public_jobs_open === 1 ? "" : "s"} on the board
                </Link>
              }
            />
            <CardBody>
              <Breakdown title="Requests" counts={data.requests_by_status as Record<string, number>} href="/requests?status=" />
              <Breakdown title="Jobs" counts={data.jobs_by_status as Record<string, number>} href="/jobs?status=" />
            </CardBody>
          </Card>
          <Card className="lg:col-span-3">
            <CardHeader title="Catalogue" />
            <CardBody className="grid gap-6 sm:grid-cols-2">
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
    <div>
      <dt className="text-xs text-subtle">{label}</dt>
      <dd className="font-display text-2xl text-text">{num(value)}</dd>
    </div>
  );
}

/** Counts by status as proportional bars; each row links to the filtered list. */
function Breakdown({ title, counts, href }: { title?: string; counts: Record<string, number>; href?: string }) {
  const entries = Object.entries(counts ?? {}).filter(([, n]) => n > 0).sort((a, b) => b[1] - a[1]);
  const max = Math.max(1, ...entries.map(([, n]) => n));
  return (
    <div className="mt-4 first:mt-0">
      {title ? <p className="mb-2 text-xs font-semibold tracking-wide text-subtle uppercase">{title}</p> : null}
      {entries.length === 0 ? (
        <p className="text-sm text-muted">Nothing yet.</p>
      ) : (
        <ul className="space-y-2">
          {entries.map(([status, n]) => {
            const row = (
              <>
                <div className="flex items-center justify-between gap-2">
                  <StatusBadge status={status} />
                  <span className="text-sm font-medium text-text tabular-nums">{num(n)}</span>
                </div>
                <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-surface-2">
                  <div className="h-full rounded-full bg-primary/70" style={{ width: `${(n / max) * 100}%` }} />
                </div>
              </>
            );
            return <li key={status}>{href ? <Link href={`${href}${status}`} className="block rounded-md hover:opacity-80">{row}</Link> : row}</li>;
          })}
        </ul>
      )}
    </div>
  );
}
