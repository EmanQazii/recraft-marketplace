"use client";

import { Archive, Check, X } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { coords, PinMap } from "@/components/map/pin-map";
import { ActionButtons, type ActionSpec } from "@/components/ui/actions";
import { StatusBadge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { Gallery, Timeline } from "@/components/ui/media";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminListingDetail } from "@/lib/api/types";
import { dateTime, label, mm, num, rs } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";

/** Reason for a status change, or which fields an edit changed (old → new). */
function eventBody(data: Record<string, unknown> | null | undefined): React.ReactNode {
  if (!data) return undefined;
  if (typeof data.reason === "string") return `“${data.reason}”`;
  const changes = data.changes as Record<string, { old: unknown; new: unknown }> | undefined;
  if (changes) {
    return Object.entries(changes)
      .map(([k, v]) => `${label(k)}: ${String(v.old ?? "—")} → ${String(v.new ?? "—")}`)
      .join(" · ");
  }
  return undefined;
}

export default function ListingDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const path = `/admin/listings/${id}`;
  const q = useApi<AdminListingDetail>(path);
  const act = useAction(
    ({ action, text }: { action: string; text: string | null }) =>
      api<AdminListingDetail>(`${path}/${action}`, { method: "POST", body: action === "approve" ? { note: text } : { reason: text } }),
    { success: (d) => `Listing is now ${label(d.listing.status).toLowerCase()}.`, invalidate: ["/admin/listings", ...ALWAYS] },
  );
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const { listing: l, seller, events } = q.data;
  const run = (action: string) => (text: string | null) => act.mutateAsync({ action, text });

  const actions: ActionSpec[] = [];
  if (l.status === "pending_review") {
    actions.push(
      { key: "approve", label: "Approve", mode: "confirm", variant: "primary", icon: <Check className="size-4" />, title: "Approve this listing?", description: "It goes live and buyers can order it.", run: run("approve") },
      { key: "reject", label: "Reject", mode: "reason", variant: "danger", icon: <X className="size-4" />, title: "Reject this listing?", description: "The seller sees your reason and can fix and resubmit.", run: run("reject") },
    );
  }
  if (l.status !== "archived" && l.status !== "pending_review") {
    actions.push({ key: "remove", label: "Remove", mode: "reason", variant: "danger", icon: <Archive className="size-4" />, title: "Remove this listing?", description: "It is archived and disappears from search. Use this for listings that break the rules.", run: run("remove") });
  }
  if (l.status === "pending_review") {
    actions.push({ key: "remove", label: "Remove", mode: "reason", variant: "secondary", icon: <Archive className="size-4" />, title: "Remove this listing?", description: "Archive it outright instead of sending it back to the seller.", run: run("remove") });
  }

  return (
    <>
      <PageHeader back={{ href: "/listings", label: "Material listings" }} title={l.title} meta={<StatusBadge status={l.status} />} actions={<ActionButtons actions={actions} />} />
      <DetailGrid
        main={
          <>
            {seller.status !== "approved" ? <Notice title="Seller is not approved">The seller profile is {seller.status}; the listing cannot be approved until it is.</Notice> : null}
            {l.status === "pending_review" && l.missing_for_submit?.length ? <Notice title="Incomplete">{l.missing_for_submit.join(" · ")}</Notice> : null}
            {l.rejection_reason ? <Notice tone="danger" title="Last rejection reason">{l.rejection_reason}</Notice> : null}
            <Card>
              <CardHeader title="Photos" subtitle={`${l.images?.length ?? 0} photo${l.images?.length === 1 ? "" : "s"}`} />
              <CardBody><Gallery images={l.images ?? []} alt={l.title} /></CardBody>
            </Card>
            <Card>
              <CardHeader title="Material" />
              <CardBody>
                <KeyValue
                  columns={3}
                  items={[
                    ["Type", l.material_type.name],
                    ["Size (L × W × T)", mm(l.length_mm, l.width_mm, l.thickness_mm)],
                    ["Grade", label(l.grade)],
                    ["Quantity", num(l.quantity)],
                    ["Price per piece", rs(l.price)],
                    ["Weight per piece", l.weight_kg != null ? `${num(l.weight_kg, 1)} kg` : "—"],
                    ["Colour", l.colour ?? "—"],
                    ["Finish", l.finish ?? "—"],
                    ["Delivery", l.delivery_available ? "Seller delivers" : "Pickup only"],
                  ]}
                />
                {l.description ? <p className="mt-4 text-sm whitespace-pre-line text-text">{l.description}</p> : null}
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="History" />
              <CardBody>
                <Timeline
                  items={(events ?? []).map((e) => ({
                    at: e.created_at,
                    title: (
                      <>
                        {label(e.event_type)}
                        {e.from_status || e.to_status ? <span className="text-muted"> · {label(e.from_status) || "—"} → {label(e.to_status) || "—"}</span> : null}
                      </>
                    ),
                    body: eventBody(e.data),
                  }))}
                />
              </CardBody>
            </Card>
          </>
        }
        side={
          <>
            <Card>
              <CardHeader title="Seller" />
              <CardBody>
                <KeyValue
                  columns={1}
                  items={[
                    ["Business", <Link key="s" href={`/approvals/seller/${seller.id}`} className="text-primary hover:underline">{seller.business_name}</Link>],
                    ["Profile", <StatusBadge key="st" status={seller.status} />],
                    ["Owner", <Link key="u" href={`/users/${seller.user_id}`} className="text-primary hover:underline">{seller.user_full_name}</Link>],
                    ["Email", seller.user_email],
                    ["City", seller.city],
                    ["Other listings", <Link key="o" href={`/listings?seller_id=${seller.id}&status=active`} className="text-primary hover:underline">View active</Link>],
                  ]}
                />
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Dates" />
              <CardBody>
                <KeyValue columns={1} items={[["Created", dateTime(l.created_at)], ["Submitted", dateTime(l.submitted_at)], ["Published", dateTime(l.published_at)], ["Last change", dateTime(l.updated_at)]]} />
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Pickup pin" subtitle={coords(l.location)} />
              <CardBody><PinMap points={[l.location ? { ...l.location, label: l.title } : null]} /></CardBody>
            </Card>
          </>
        }
      />
    </>
  );
}
