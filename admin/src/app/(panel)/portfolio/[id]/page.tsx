"use client";

import { Check, X } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { ActionButtons, type ActionSpec } from "@/components/ui/actions";
import { StatusBadge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { Gallery } from "@/components/ui/media";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminPortfolio } from "@/lib/api/types";
import { dateTime } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";

export default function PortfolioDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const path = `/admin/portfolio/${id}`;
  const q = useApi<AdminPortfolio>(path);
  const act = useAction(
    ({ action, text }: { action: "approve" | "reject"; text: string | null }) =>
      api<AdminPortfolio>(`${path}/${action}`, { method: "POST", body: action === "approve" ? { note: text } : { reason: text } }),
    { success: (r) => (r.item.status === "approved" ? "Portfolio item approved." : "Portfolio item rejected."), invalidate: ["/admin/portfolio", ...ALWAYS] },
  );
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const { item, craftsman } = q.data;
  const photos = item.images ?? [];

  const actions: ActionSpec[] = [];
  if (item.status === "pending") {
    actions.push({ key: "approve", label: "Approve", mode: "confirm", variant: "primary", icon: <Check className="size-4" />, title: "Approve this work?", description: "It shows on the craftsman's public profile.", run: (t) => act.mutateAsync({ action: "approve", text: t }) });
  }
  if (item.status === "pending" || item.status === "approved") {
    actions.push({ key: "reject", label: item.status === "approved" ? "Take down" : "Reject", mode: "reason", variant: "danger", icon: <X className="size-4" />, title: item.status === "approved" ? "Take this work down?" : "Reject this work?", description: "The craftsman sees your reason.", run: (t) => act.mutateAsync({ action: "reject", text: t }) });
  }

  return (
    <>
      <PageHeader back={{ href: "/portfolio", label: "Portfolio" }} title={item.title} meta={<StatusBadge status={item.status} />} actions={<ActionButtons actions={actions} />} />
      <DetailGrid
        main={
          <>
            {item.status === "pending" && !photos.length ? <Notice title="No photos">An item needs at least one photo before it can be approved.</Notice> : null}
            {item.rejection_reason ? <Notice tone="danger" title="Rejection reason">{item.rejection_reason}</Notice> : null}
            <Card>
              <CardHeader title="Photos" subtitle={`${photos.length} photo${photos.length === 1 ? "" : "s"}`} />
              <CardBody><Gallery images={photos} alt={item.title} /></CardBody>
            </Card>
            {item.description ? (
              <Card>
                <CardHeader title="Description" />
                <CardBody><p className="text-sm whitespace-pre-line text-text">{item.description}</p></CardBody>
              </Card>
            ) : null}
          </>
        }
        side={
          <Card>
            <CardHeader title="Details" />
            <CardBody>
              <KeyValue
                columns={1}
                items={[
                  ["Craftsman", <Link key="c" href={`/approvals/craftsman/${craftsman.id}`} className="text-primary hover:underline">{craftsman.display_name}</Link>],
                  ["Craftsman profile", <StatusBadge key="s" status={craftsman.status} />],
                  ["Email", craftsman.user_email],
                  ["Category", item.category?.name ?? "—"],
                  ["Added", dateTime(item.created_at)],
                  ["Reviewed", dateTime(item.reviewed_at)],
                  ["Other work", <Link key="o" href={`/portfolio?craftsman_id=${craftsman.id}&status=approved`} className="text-primary hover:underline">Approved items</Link>],
                ]}
              />
            </CardBody>
          </Card>
        }
      />
    </>
  );
}
