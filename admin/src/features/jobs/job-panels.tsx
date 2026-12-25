"use client";

import Link from "next/link";

import { StatusBadge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import type { Job } from "@/lib/api/types";
import { date, dateTime, label, rs } from "@/lib/format";

/** The agreed money, what has been paid and the dates of a commission job. */
export function JobSummaryCard({ job }: { job: Job }) {
  const due = Math.max(job.agreed_total - job.paid_total, 0);
  return (
    <Card>
      <CardHeader title={job.title} subtitle={`Job #${job.id} · from request #${job.request_id}`} action={<StatusBadge status={job.status} />} />
      <CardBody>
        <KeyValue
          columns={3}
          items={[
            ["Customer", <Link key="c" href={`/users/${job.customer.user_id}`} className="text-primary hover:underline">{job.customer.name}</Link>],
            ["Craftsman", <Link key="w" href={`/approvals/craftsman/${job.craftsman.craftsman_id}`} className="text-primary hover:underline">{job.craftsman.name}</Link>],
            ["Workshop", job.craftsman.city ?? "—"],
            ["Labour", rs(job.labour_fee)],
            ["Material estimate", rs(job.material_estimate)],
            ["Delivery (leg 2)", `${rs(job.delivery_fee)} · ${label(job.leg2_method)}`],
            ["Agreed total", <strong key="t">{rs(job.agreed_total)}</strong>],
            ["Paid so far", rs(job.paid_total)],
            ["Still due", rs(due)],
            ["Advance", `${rs(job.advance_amount)} · ${job.advance_received ? "received" : "not yet"}`],
            ["Timeline", `${job.timeline_days} days`],
            ["Agreed date", date(job.agreed_date)],
            ["Started", dateTime(job.started_at)],
            ["Ready", dateTime(job.ready_at)],
            ["Completed", dateTime(job.completed_at)],
          ]}
        />
      </CardBody>
    </Card>
  );
}

export function JobRecordsCard({ job }: { job: Job }) {
  const rows = [
    ...job.payments.map((p) => ({ at: p.received_at, what: `${label(p.kind)} payment`, detail: rs(p.amount), note: p.note })),
    ...job.handovers.map((h) => ({ at: h.handed_at, what: `${label(h.kind)} handover`, detail: h.description, note: h.note })),
  ].sort((a, b) => b.at.localeCompare(a.at));
  return (
    <Card>
      <CardHeader title="Payments and handovers" subtitle="Recorded by the parties; no money moves through ReCraft" />
      {rows.length ? (
        <ul className="divide-y divide-border">
          {rows.map((r, i) => (
            <li key={i} className="flex flex-col gap-0.5 px-5 py-3 text-sm sm:flex-row sm:items-start sm:justify-between sm:gap-4">
              <div>
                <p className="text-text">{r.what}: <span className="font-medium">{r.detail}</span></p>
                {r.note ? <p className="text-muted">“{r.note}”</p> : null}
              </div>
              <time className="shrink-0 text-xs text-subtle">{dateTime(r.at)}</time>
            </li>
          ))}
        </ul>
      ) : (
        <p className="px-5 py-4 text-sm text-muted">Nothing recorded yet.</p>
      )}
      {job.settlement ? (
        <div className="border-t border-border px-5 py-3 text-sm">
          <p className="font-medium text-text">Cancellation settlement</p>
          <p className="text-muted">Materials spent {rs(job.settlement.materials_spent)} · refund {rs(job.settlement.refund_amount)}{job.settlement.leftover_handling ? ` · leftovers: ${job.settlement.leftover_handling}` : ""}</p>
          <p className="text-muted">“{job.settlement.note}”</p>
        </div>
      ) : null}
    </Card>
  );
}
