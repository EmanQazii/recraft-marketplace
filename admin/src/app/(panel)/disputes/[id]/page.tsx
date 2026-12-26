"use client";

import { Gavel } from "lucide-react";
import Link from "next/link";
import { use, useState } from "react";

import { Badge, StatusBadge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { Checkbox, Field, OptionCard, Textarea } from "@/components/ui/field";
import { PageHeader } from "@/components/ui/page-header";
import { JobRecordsCard, JobSummaryCard } from "@/features/jobs/job-panels";
import { OrderFactsCard, OrderItemsCard, StatusHistoryCard } from "@/features/orders/order-panels";
import { ApiError } from "@/lib/api/client";
import type { DisputeDetail, DisputeResolveIn } from "@/lib/api/types";
import { dateTime, label } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";

const OUTCOMES: { value: DisputeResolveIn["outcome"]; title: string; body: (order: boolean) => string }[] = [
  { value: "completed", title: "The work stands", body: (o) => (o ? "The order is completed as delivered." : "The job is completed as delivered.") },
  { value: "cancelled", title: "Call it off", body: (o) => (o ? "The order is cancelled. You can put the items back on sale." : "The job is cancelled; record the settlement on the job.") },
  { value: "settled", title: "Settled another way", body: () => "The parties agreed something else. Describe it in the note." },
];

export default function DisputeDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const path = `/admin/disputes/${id}`;
  const q = useApi<DisputeDetail>(path);
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const d = q.data;
  const isOrder = d.subject === "order";

  return (
    <>
      <PageHeader
        back={{ href: "/disputes", label: "Disputes" }}
        title={isOrder ? `Order #${d.order_id} dispute` : `Job #${d.job_id} dispute`}
        meta={
          <>
            <StatusBadge status={d.status} />
            {d.outcome ? <StatusBadge status={d.outcome} /> : null}
            <Badge tone="muted">Opened {dateTime(d.created_at)}</Badge>
          </>
        }
      />
      <DetailGrid
        main={
          <>
            <Card>
              <CardHeader title="The complaint" />
              <CardBody>
                <blockquote className="rounded-[var(--radius-panel)] border-l-4 border-warning-fill bg-surface-2 px-4 py-3.5 text-[15px] leading-relaxed whitespace-pre-line text-text">{d.reason}</blockquote>
                <div className="mt-4 grid gap-4 sm:grid-cols-2">
                  <Party title="Raised by" p={d.raised_by} />
                  <Party title="Other party" p={d.other_party} />
                </div>
              </CardBody>
            </Card>
            {d.order_detail ? (
              <>
                <OrderItemsCard order={d.order_detail} />
                <OrderFactsCard order={d.order_detail} buyerName={d.order?.buyer_name} />
                <StatusHistoryCard history={d.order_detail.history} />
              </>
            ) : null}
            {d.job_detail ? (
              <>
                <JobSummaryCard job={d.job_detail} />
                <JobRecordsCard job={d.job_detail} />
                <StatusHistoryCard history={d.job_detail.history} />
              </>
            ) : null}
          </>
        }
        side={d.status === "open" ? <ResolveForm id={d.id} isOrder={isOrder} /> : <Decision d={d} />}
      />
    </>
  );
}

function Party({ title, p }: { title: string; p: DisputeDetail["raised_by"] }) {
  return (
    <div className="rounded-[var(--radius-panel)] bg-surface-2 p-3.5 text-sm">
      <p className="text-xs text-subtle">{title}</p>
      <p className="mt-0.5 font-medium text-text">
        <Link href={`/users/${p.user_id}`} className="hover:underline">{p.name}</Link> <Badge tone="muted">{p.role}</Badge>
      </p>
      <p className="text-muted">{p.phone}</p>
    </div>
  );
}

function Decision({ d }: { d: DisputeDetail }) {
  return (
    <Card>
      <CardHeader title="Decision" />
      <CardBody>
        <KeyValue
          columns={1}
          items={[
            ["Outcome", <StatusBadge key="o" status={d.outcome} />],
            ["Stock restored", d.subject === "order" ? (d.restore_stock ? "Yes" : "No") : "—"],
            ["Decided", dateTime(d.resolved_at)],
          ]}
        />
        {d.resolution_note ? <p className="mt-4 rounded-[var(--radius-panel)] bg-surface-2 p-3.5 text-sm text-text">“{d.resolution_note}”</p> : null}
      </CardBody>
    </Card>
  );
}

function ResolveForm({ id, isOrder }: { id: number; isOrder: boolean }) {
  const [outcome, setOutcome] = useState<DisputeResolveIn["outcome"] | null>(null);
  const [note, setNote] = useState("");
  const [restore, setRestore] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  const resolve = useAction((body: DisputeResolveIn) => api<DisputeDetail>(`/admin/disputes/${id}/resolve`, { method: "POST", body }), {
    success: "Dispute resolved. Both parties are notified.",
    invalidate: ["/admin/disputes", "/admin/orders", "/admin/jobs", ...ALWAYS],
  });
  const trimmed = note.trim();
  const valid = !!outcome && trimmed.length >= 3 && trimmed.length <= 1000;

  async function submit() {
    if (!outcome) return;
    setError(null);
    try {
      await resolve.mutateAsync({ outcome, note: trimmed, restore_stock: isOrder && outcome === "cancelled" ? restore : false });
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Could not resolve the dispute.");
      setConfirming(false);
    }
  }

  return (
    <Card>
      <CardHeader title="Resolve" subtitle="No money moves through ReCraft; your decision sets the record and the status." />
      <CardBody className="space-y-4">
        <fieldset className="space-y-2">
          <legend className="mb-2 text-sm font-medium text-text">Outcome</legend>
          {OUTCOMES.map((o) => (
            <OptionCard
              key={o.value}
              name="outcome"
              value={o.value}
              checked={outcome === o.value}
              onChange={() => {
                setOutcome(o.value);
                setConfirming(false);
              }}
              title={o.title}
              description={o.body(isOrder)}
            />
          ))}
        </fieldset>
        {isOrder && outcome === "cancelled" ? (
          <div className="rounded-[var(--radius-panel)] bg-surface-2 px-4 py-3">
            <Checkbox label="Put the items back on sale" hint="The listings become active again with their stock." checked={restore} onChange={(e) => setRestore(e.target.checked)} />
          </div>
        ) : null}
        <Field label="Note to both parties" htmlFor="dn" hint={`Shown to both sides and kept in the log. At least 3 characters (${trimmed.length}/1000).`}>
          <Textarea id="dn" value={note} onChange={(e) => setNote(e.target.value)} rows={5} maxLength={1000} />
        </Field>
        {error ? <Notice tone="danger">{error}</Notice> : null}
        {confirming ? (
          <div className="space-y-2 rounded-[var(--radius-panel)] bg-warning-deep p-3.5 text-sm">
            <p className="text-text">Resolve as <strong>{label(outcome)}</strong>? This cannot be undone.</p>
            <div className="flex gap-2">
              <Button variant="primary" size="sm" loading={resolve.isPending} onClick={submit}>Yes, resolve</Button>
              <Button variant="ghost" size="sm" onClick={() => setConfirming(false)}>Back</Button>
            </div>
          </div>
        ) : (
          <Button variant="primary" className="w-full" icon={<Gavel className="size-4" />} disabled={!valid} onClick={() => setConfirming(true)}>
            Resolve dispute
          </Button>
        )}
      </CardBody>
    </Card>
  );
}
