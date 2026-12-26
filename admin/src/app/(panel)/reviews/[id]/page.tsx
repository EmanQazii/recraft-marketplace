"use client";

import { Eye, EyeOff } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { ActionButtons } from "@/components/ui/actions";
import { Badge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import { Stars } from "@/components/ui/stars";
import type { AdminLog, AdminReview, Page } from "@/lib/api/types";
import { dateTime } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";
import { LogList } from "../../activity/log-list";

export default function ReviewDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const path = `/admin/reviews/${id}`;
  const q = useApi<AdminReview>(path);
  const logs = useApi<Page<AdminLog>>("/admin/logs", { entity_type: "review", entity_id: id, limit: 10 });
  const act = useAction(
    ({ action, text }: { action: "hide" | "unhide"; text: string | null }) =>
      api<AdminReview>(`${path}/${action}`, { method: "POST", body: action === "unhide" ? { note: text } : { reason: text } }),
    { success: (r) => (r.is_removed ? "Review hidden." : "Review shown again."), invalidate: ["/admin/reviews", ...ALWAYS] },
  );
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const r = q.data;

  return (
    <>
      <PageHeader
        back={{ href: "/reviews", label: "Reviews" }}
        title={`Review by ${r.reviewer_name}`}
        meta={<><Stars rating={r.rating} />{r.is_removed ? <Badge tone="negative">Hidden</Badge> : <Badge tone="positive">Visible</Badge>}</>}
        actions={
          <ActionButtons
            actions={[
              r.is_removed
                ? { key: "unhide", label: "Show again", mode: "confirm", variant: "primary", icon: <Eye className="size-4" />, title: "Show this review again?", description: "It returns to the craftsman's profile and average.", run: (t) => act.mutateAsync({ action: "unhide", text: t }) }
                : { key: "hide", label: "Hide", mode: "reason", variant: "danger", icon: <EyeOff className="size-4" />, title: "Hide this review?", description: "It leaves public lists and the rating average. The reviewer sees your reason.", run: (t) => act.mutateAsync({ action: "hide", text: t }) },
            ]}
          />
        }
      />
      <DetailGrid
        main={
          <>
            {r.is_removed ? <Notice tone="danger" title="Hidden from the public">Only admins and the reviewer can see it.</Notice> : null}
            <Card>
              <CardHeader title="Review" subtitle={dateTime(r.created_at)} />
              <CardBody>
                <p className="text-sm whitespace-pre-line text-text">{r.comment || <em className="text-muted">The reviewer left only a rating.</em>}</p>
                {r.reply ? (
                  <div className="mt-4 rounded-[var(--radius-panel)] border-l-4 border-primary bg-surface-2 p-3.5 text-sm">
                    <p className="text-xs text-subtle">Craftsman&apos;s reply · {dateTime(r.replied_at)}</p>
                    <p className="mt-1 text-text">{r.reply}</p>
                  </div>
                ) : null}
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Moderation history" />
              <LogList logs={logs.data?.items} loading={logs.isLoading} />
            </Card>
          </>
        }
        side={
          <Card>
            <CardHeader title="About" />
            <CardBody>
              <KeyValue
                columns={1}
                items={[
                  ["Reviewer", <Link key="u" href={`/users/${r.reviewer_id}`} className="text-primary hover:underline">{r.reviewer_name}</Link>],
                  r.seller_id
                    ? ["Seller", <Link key="s" href={`/approvals/seller/${r.seller_id}`} className="text-primary hover:underline">Seller #{r.seller_id}</Link>]
                    : ["Craftsman", <Link key="c" href={`/approvals/craftsman/${r.craftsman_id}`} className="text-primary hover:underline">Craftsman #{r.craftsman_id}</Link>],
                  ["For", r.product_id ? <Link key="p" href={`/products/${r.product_id}`} className="text-primary hover:underline">{r.product_title ?? `Product #${r.product_id}`}</Link> : r.job_id ? <Link key="j" href={`/jobs/${r.job_id}`} className="text-primary hover:underline">Job #{r.job_id}</Link> : r.item_title ?? "—"],
                  ["Order", r.order_id ? <Link key="o" href={`/orders/${r.order_id}`} className="text-primary hover:underline">Order #{r.order_id}</Link> : "—"],
                  r.seller_id
                    ? ["Other reviews", <Link key="a" href={`/reviews?seller_id=${r.seller_id}`} className="text-primary hover:underline">This seller</Link>]
                    : ["Other reviews", <Link key="a" href={`/reviews?craftsman_id=${r.craftsman_id}`} className="text-primary hover:underline">This craftsman</Link>],
                ]}
              />
            </CardBody>
          </Card>
        }
      />
    </>
  );
}
