"use client";

import { Archive, Check, Recycle, X } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { coords, PinMap } from "@/components/map/pin-map";
import { ActionButtons, type ActionSpec } from "@/components/ui/actions";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { Gallery } from "@/components/ui/media";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminProduct } from "@/lib/api/types";
import { dateTime, label, num, rs } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";

export default function ProductDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const path = `/admin/products/${id}`;
  const q = useApi<AdminProduct>(path);
  const act = useAction(
    ({ action, text }: { action: string; text: string | null }) =>
      api<AdminProduct>(`${path}/${action}`, { method: "POST", body: action === "approve" ? { note: text } : { reason: text } }),
    { success: (r) => `Product is now ${label(r.product.status).toLowerCase()}.`, invalidate: ["/admin/products", ...ALWAYS] },
  );
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const { product: p, craftsman } = q.data;
  const run = (action: string) => (t: string | null) => act.mutateAsync({ action, text: t });
  const size = [p.length_mm, p.width_mm, p.height_mm].every((v) => v) ? `${p.length_mm} × ${p.width_mm} × ${p.height_mm} mm` : "—";

  const actions: ActionSpec[] = [];
  if (p.status === "pending_review") {
    actions.push(
      { key: "approve", label: "Approve", mode: "confirm", variant: "primary", icon: <Check className="size-4" />, title: "Approve this product?", description: "It goes live in the shop.", run: run("approve") },
      { key: "reject", label: "Reject", mode: "reason", variant: "danger", icon: <X className="size-4" />, title: "Reject this product?", description: "The craftsman sees your reason and can fix and resubmit.", run: run("reject") },
    );
  }
  if (p.status !== "archived") {
    actions.push({ key: "remove", label: "Remove", mode: "reason", variant: p.status === "pending_review" ? "secondary" : "danger", icon: <Archive className="size-4" />, title: "Remove this product?", description: "It is archived and disappears from the shop.", run: run("remove") });
  }

  return (
    <>
      <PageHeader back={{ href: "/products", label: "Products" }} title={p.title} meta={<><StatusBadge status={p.status} /><Badge>{p.category.name}</Badge></>} actions={<ActionButtons actions={actions} />} />
      <DetailGrid
        main={
          <>
            {craftsman.status !== "approved" ? <Notice title="Craftsman is not approved">The craftsman profile is {craftsman.status}; the product cannot be approved until it is.</Notice> : null}
            {p.status === "pending_review" && p.missing_for_submit?.length ? <Notice title="Incomplete">{p.missing_for_submit.join(" · ")}</Notice> : null}
            {p.rejection_reason ? <Notice tone="danger" title="Last rejection reason">{p.rejection_reason}</Notice> : null}
            <Card>
              <CardHeader title="Photos" subtitle={`${p.images?.length ?? 0} photo${p.images?.length === 1 ? "" : "s"}`} />
              <CardBody><Gallery images={p.images ?? []} alt={p.title} /></CardBody>
            </Card>
            <Card>
              <CardHeader title="Product" />
              <CardBody>
                <KeyValue
                  columns={3}
                  items={[
                    ["Price", rs(p.price)],
                    ["In stock", num(p.quantity)],
                    ["Size (L × W × H)", size],
                    ["Weight", p.weight_kg != null ? `${num(p.weight_kg, 1)} kg` : "—"],
                    ["Delivery", p.delivery_available ? "Craftsman delivers" : "Pickup only"],
                  ]}
                />
                {p.description ? <p className="mt-4 text-sm whitespace-pre-line text-text">{p.description}</p> : null}
              </CardBody>
            </Card>
            <Card>
              <CardHeader
                title={<span className="inline-flex items-center gap-2"><Recycle className="size-4 text-primary" /> Reclaimed material</span>}
                subtitle={p.reclaimed ? (p.reclaimed.verified ? `Verified${p.reclaimed.reused_kg != null ? ` · ${num(p.reclaimed.reused_kg, 1)} kg reused` : ""}` : "Claimed, not verified") : "No sources given"}
              />
              {p.reclaimed?.sources.length ? (
                <ul className="mt-1 divide-y divide-border pb-2">
                  {p.reclaimed.sources.map((s) => (
                    <li key={s.id} className="flex items-start justify-between gap-3 px-5 py-3 text-sm">
                      <div>
                        <p className="text-text">
                          {s.listing_id ? <Link href={`/listings/${s.listing_id}`} className="hover:underline">{s.title ?? "Listing"}</Link> : s.title ?? "Source no longer exists"}
                        </p>
                        <p className="text-xs text-muted">
                          {label(s.kind)}
                          {s.order_id ? <> · <Link href={`/orders/${s.order_id}`} className="text-primary hover:underline">order #{s.order_id}</Link></> : null}
                          {s.job_id ? <> · <Link href={`/jobs/${s.job_id}`} className="text-primary hover:underline">job #{s.job_id}</Link></> : null}
                          {s.weight_kg != null ? ` · ${num(s.weight_kg, 1)} kg` : ""}
                          {s.note ? ` · “${s.note}”` : ""}
                        </p>
                      </div>
                      {s.verified ? <Badge tone="positive">Verified</Badge> : <Badge tone="waiting">Self-declared</Badge>}
                    </li>
                  ))}
                </ul>
              ) : null}
            </Card>
          </>
        }
        side={
          <>
            <Card>
              <CardHeader title="Craftsman" />
              <CardBody>
                <KeyValue
                  columns={1}
                  items={[
                    ["Name", <Link key="c" href={`/approvals/craftsman/${craftsman.id}`} className="text-primary hover:underline">{craftsman.display_name}</Link>],
                    ["Profile", <StatusBadge key="s" status={craftsman.status} />],
                    ["Email", craftsman.user_email],
                    ["Other products", <Link key="o" href={`/products?craftsman_id=${craftsman.id}&status=active`} className="text-primary hover:underline">View active</Link>],
                  ]}
                />
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Dates" />
              <CardBody>
                <KeyValue columns={1} items={[["Created", dateTime(p.created_at)], ["Submitted", dateTime(p.submitted_at)], ["Reviewed", dateTime(p.reviewed_at)], ["Published", dateTime(p.published_at)]]} />
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Workshop pin" subtitle={coords(p.location)} />
              <CardBody><PinMap points={[p.location ? { ...p.location, label: p.title } : null]} /></CardBody>
            </Card>
          </>
        }
      />
    </>
  );
}
