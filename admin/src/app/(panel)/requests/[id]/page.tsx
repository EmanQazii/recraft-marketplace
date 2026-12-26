"use client";

import { Briefcase, MessagesSquare } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { coords, PinMap } from "@/components/map/pin-map";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { ButtonLink } from "@/components/ui/button";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { Gallery } from "@/components/ui/media";
import { PageHeader } from "@/components/ui/page-header";
import { VisibilityBadge } from "@/features/requests/visibility-badge";
import type { Invitation, RequestOut } from "@/lib/api/types";
import { dateTime, label, rs } from "@/lib/format";
import { useApi } from "@/lib/hooks/use-api";

export default function RequestDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const q = useApi<RequestOut>(`/admin/requests/${id}`);
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const r = q.data;
  const isPublic = r.visibility === "open";
  const sizes = Object.entries(r.sizes ?? {});

  return (
    <>
      <PageHeader
        back={{ href: "/requests", label: "Project requests" }}
        title={r.title}
        meta={<><StatusBadge status={r.status} /><VisibilityBadge visibility={r.visibility ?? "direct"} /><Badge tone="muted">{label(r.request_type)}</Badge></>}
        actions={
          <div className="flex flex-wrap gap-2">
            {r.job_id ? <ButtonLink href={`/jobs/${r.job_id}`} variant="primary" icon={<Briefcase className="size-4" />}>Job #{r.job_id}</ButtonLink> : null}
            <ButtonLink href={`/conversations?context_type=request&context_id=${r.id}`} icon={<MessagesSquare className="size-4" />}>Chats</ButtonLink>
          </div>
        }
      />
      <DetailGrid
        main={
          <>
            {isPublic ? (
              <Notice tone="info" title={r.accepting_quotes ? "On the job board" : "Off the job board"}>
                {r.accepting_quotes
                  ? `Craftsmen near the delivery pin can quote until ${dateTime(r.open_until)}. ${r.quote_count ?? 0} quoted so far.`
                  : `No new quotes: the board closed ${r.open_until ? `on ${dateTime(r.open_until)}` : ""} or the quote limit was reached.`}
              </Notice>
            ) : null}
            <Card>
              <CardHeader title="What they want" subtitle={`Posted ${dateTime(r.created_at)}`} />
              <CardBody className="space-y-4">
                {r.description ? <p className="text-sm whitespace-pre-line text-text">{r.description}</p> : <p className="text-sm text-muted">No description.</p>}
                <KeyValue
                  columns={3}
                  items={[
                    ["Template", r.template ? <Link key="t" href={`/templates/${r.template.id}`} className="text-primary hover:underline">{r.template.title}</Link> : "Custom piece"],
                    ["Material", label(r.material_mode)],
                    ["Budget", r.budget ? rs(r.budget) : "Not given"],
                    ...(sizes.map(([k, v]) => [label(k), String(v)]) as [string, string][]),
                    ["Saved plan", r.plan_id ? `Plan #${r.plan_id}` : "—"],
                  ]}
                />
                {r.images?.length ? <Gallery images={r.images} alt={r.title} /> : null}
              </CardBody>
            </Card>
            <Card>
              <CardHeader title={isPublic ? "Craftsmen who quoted" : "Invited craftsmen"} subtitle={`${r.invitations.length} ${isPublic ? "joined" : "invited"}`} />
              {r.invitations.length ? (
                <ul className="mt-1 divide-y divide-border pb-2">
                  {r.invitations.map((inv) => <InvitationRow key={inv.id} inv={inv} />)}
                </ul>
              ) : (
                <p className="px-5 py-4 text-sm text-muted">{isPublic ? "No craftsman has quoted yet." : "No invitations."}</p>
              )}
            </Card>
          </>
        }
        side={
          <>
            <Card>
              <CardHeader title="Customer" />
              <CardBody>
                <KeyValue
                  columns={1}
                  items={[
                    ["Name", r.customer_name],
                    ["Their requests", <Link key="o" href={`/requests?q=${encodeURIComponent(r.customer_name)}`} className="text-primary hover:underline">Search</Link>],
                    ["Delivery address", r.delivery_address ?? "—"],
                    ["Last change", dateTime(r.updated_at)],
                  ]}
                />
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Delivery pin" subtitle={coords(r.delivery_location)} />
              <CardBody><PinMap points={[r.delivery_location ? { ...r.delivery_location, label: r.title } : null]} /></CardBody>
            </Card>
          </>
        }
      />
    </>
  );
}

function InvitationRow({ inv }: { inv: Invitation }) {
  const q = inv.quote;
  return (
    <li className="px-5 py-3 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link href={`/approvals/craftsman/${inv.craftsman.id}`} className="font-medium text-text hover:underline">
          {inv.craftsman.display_name}
          {inv.craftsman.city ? <span className="font-normal text-muted"> · {inv.craftsman.city}</span> : null}
          {inv.craftsman.rating_avg != null ? <span className="font-normal text-muted"> · {inv.craftsman.rating_avg.toFixed(1)} ★</span> : null}
        </Link>
        <StatusBadge status={inv.status} />
      </div>
      {q ? (
        <div className="mt-2 grid gap-x-6 gap-y-1 rounded-[var(--radius-panel)] bg-surface-2 p-3.5 text-xs text-muted sm:grid-cols-3">
          <span>Total <strong className="text-sm text-text">{rs(q.total)}</strong></span>
          <span>Labour {rs(q.labour_fee)} · material {rs(q.material_estimate)} · delivery {rs(q.delivery_fee)}</span>
          <span>{q.timeline_days} days · v{q.version} · {label(q.status)} · valid to {dateTime(q.valid_until)}</span>
          {q.notes ? <span className="sm:col-span-3">“{q.notes}”</span> : null}
        </div>
      ) : inv.decline_reason ? (
        <p className="mt-1 text-xs text-muted">Declined: “{inv.decline_reason}”</p>
      ) : (
        <p className="mt-1 text-xs text-muted">No quote yet{inv.expires_at ? ` · respond by ${dateTime(inv.expires_at)}` : ""}</p>
      )}
    </li>
  );
}
