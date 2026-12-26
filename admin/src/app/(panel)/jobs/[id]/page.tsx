"use client";

import { ClipboardList, Gavel, MessagesSquare } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { coords, PinMap } from "@/components/map/pin-map";
import { StatusBadge } from "@/components/ui/badge";
import { ButtonLink } from "@/components/ui/button";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import { JobRecordsCard, JobSummaryCard } from "@/features/jobs/job-panels";
import { StatusHistoryCard } from "@/features/orders/order-panels";
import type { Job } from "@/lib/api/types";
import { dateTime, label, rs } from "@/lib/format";
import { useApi } from "@/lib/hooks/use-api";

export default function JobDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const q = useApi<Job>(`/admin/jobs/${id}`);
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const j = q.data;

  return (
    <>
      <PageHeader
        back={{ href: "/jobs", label: "Jobs" }}
        title={j.title}
        meta={<StatusBadge status={j.status} />}
        actions={
          <div className="flex flex-wrap gap-2">
            {j.dispute ? <ButtonLink href={`/disputes/${j.dispute.id}`} variant={j.dispute.status === "open" ? "primary" : "secondary"} icon={<Gavel className="size-4" />}>Dispute</ButtonLink> : null}
            <ButtonLink href={`/requests/${j.request_id}`} icon={<ClipboardList className="size-4" />}>Request #{j.request_id}</ButtonLink>
            <ButtonLink href={`/conversations?context_type=job&context_id=${j.id}`} icon={<MessagesSquare className="size-4" />}>Chats</ButtonLink>
          </div>
        }
      />
      <DetailGrid
        main={
          <>
            {j.dispute?.status === "open" ? <Notice tone="danger" title="Open dispute">{j.dispute.reason}</Notice> : null}
            {j.failed_order_ids?.length ? <Notice title="Material orders need re-sourcing">Orders {j.failed_order_ids.map((o) => `#${o}`).join(", ")} were rejected, cancelled or expired; the customer must re-source or cancel.</Notice> : null}
            <JobSummaryCard job={j} />
            <Card>
              <CardHeader title="Material orders to the workshop" subtitle="Leg 1: bought on ReCraft and delivered to the craftsman" />
              {j.orders.length ? (
                <ul className="mt-1 divide-y divide-border pb-2">
                  {j.orders.map((o) => (
                    <li key={o.id} className="flex items-center justify-between gap-3 px-5 py-3 text-sm">
                      <Link href={`/orders/${o.id}`} className="min-w-0 truncate text-text hover:underline">
                        Order #{o.id} · {o.provider.name} · {o.items.map((i) => i.title).join(", ")}
                      </Link>
                      <span className="flex shrink-0 items-center gap-2"><span className="text-muted">{rs(o.total)}</span><StatusBadge status={o.status} /></span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="px-5 py-4 text-sm text-muted">No linked orders: the material comes from the customer or the craftsman.</p>
              )}
            </Card>
            <JobRecordsCard job={j} />
            <StatusHistoryCard history={j.history} />
          </>
        }
        side={
          <>
            <Card>
              <CardHeader title="Terms" />
              <CardBody>
                <KeyValue
                  columns={1}
                  items={[
                    ["Leg 2", label(j.leg2_method)],
                    ["Offcuts may be relisted", j.offcut_relist_consent ? "Yes" : "No"],
                    ["Final payment", j.final_received ? "Received" : "Not yet"],
                    ["Plan", j.plan_id ? `Plan #${j.plan_id} (recomputed at the workshop)` : "—"],
                    ["Created", dateTime(j.created_at)],
                    ["Closed", dateTime(j.closed_at)],
                  ]}
                />
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Workshop" subtitle={j.craftsman.address ?? coords(j.craftsman.location)} />
              <CardBody>
                <PinMap points={[j.craftsman.location ? { ...j.craftsman.location, label: j.craftsman.name } : null]} />
                <p className="mt-3 text-sm text-muted">{j.craftsman.name}{j.craftsman.phone ? ` · ${j.craftsman.phone}` : ""} · customer {j.customer.name}{j.customer.phone ? ` · ${j.customer.phone}` : ""}</p>
              </CardBody>
            </Card>
          </>
        }
      />
    </>
  );
}
