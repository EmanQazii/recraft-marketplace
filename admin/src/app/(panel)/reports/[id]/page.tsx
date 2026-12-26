"use client";

import { CheckCheck, ExternalLink, XCircle } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { ActionButtons } from "@/components/ui/actions";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { ButtonLink } from "@/components/ui/button";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminLog, AdminReport, Page } from "@/lib/api/types";
import { dateTime, label } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";
import { adminHref } from "@/lib/links";
import { LogList } from "../../activity/log-list";

export default function ReportDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const path = `/admin/reports/${id}`;
  const q = useApi<AdminReport>(path);
  const logs = useApi<Page<AdminLog>>("/admin/logs", { entity_type: "report", entity_id: id, limit: 10 });
  const act = useAction(
    ({ action, text }: { action: "resolve" | "dismiss"; text: string | null }) =>
      api<AdminReport>(`${path}/${action}`, { method: "POST", body: action === "dismiss" ? { note: text } : { reason: text } }),
    { success: (r) => `Report ${r.status}.`, invalidate: ["/admin/reports", ...ALWAYS] },
  );
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const r = q.data;
  const href = adminHref(r.target_type, r.target_id);
  const open = r.status === "open" || r.status === "reviewed";

  return (
    <>
      <PageHeader
        back={{ href: "/reports", label: "User reports" }}
        title={`Report on ${label(r.target_type).toLowerCase()} #${r.target_id}`}
        meta={<><StatusBadge status={r.status} /><Badge tone="waiting">{label(r.reason)}</Badge></>}
        actions={
          <div className="flex flex-wrap gap-2">
            {href ? <ButtonLink href={href} icon={<ExternalLink className="size-4" />}>Open {label(r.target_type).toLowerCase()}</ButtonLink> : null}
            {open ? (
              <ActionButtons
                actions={[
                  { key: "resolve", label: "Mark actioned", mode: "reason", variant: "primary", icon: <CheckCheck className="size-4" />, title: "What did you do?", description: "For example: “Listing removed for false photos.” This goes to the log, not the reporter.", run: (t) => act.mutateAsync({ action: "resolve", text: t }) },
                  { key: "dismiss", label: "Dismiss", mode: "confirm", variant: "secondary", icon: <XCircle className="size-4" />, title: "Dismiss this report?", description: "Nothing here breaks the rules.", run: (t) => act.mutateAsync({ action: "dismiss", text: t }) },
                ]}
              />
            ) : null}
          </div>
        }
      />
      <DetailGrid
        main={
          <>
            {r.open_reports_on_target > 1 ? <Notice title={`${r.open_reports_on_target} open reports on this item`}><Link href={`/reports?target_type=${r.target_type}&target_id=${r.target_id}&status=open`} className="underline">See them all</Link></Notice> : null}
            {!r.target_label ? <Notice tone="info">The reported item no longer exists.</Notice> : null}
            <Card>
              <CardHeader title={r.target_label ?? `${label(r.target_type)} #${r.target_id}`} subtitle={`${label(r.target_type)} · reported ${dateTime(r.created_at)}`} />
              <CardBody>
                <p className="text-xs text-subtle">Reason</p>
                <p className="text-sm font-medium text-text">{label(r.reason)}</p>
                <p className="mt-3 text-xs text-subtle">What the reporter said</p>
                <p className="text-sm whitespace-pre-line text-text">{r.details || <em className="text-muted">No details given.</em>}</p>
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Decision history" />
              <LogList logs={logs.data?.items} loading={logs.isLoading} />
            </Card>
          </>
        }
        side={
          <Card>
            <CardHeader title="People" />
            <CardBody>
              <KeyValue
                columns={1}
                items={[
                  ["Reporter", <Link key="r" href={`/users/${r.reporter.user_id}`} className="text-primary hover:underline">{r.reporter.name}</Link>],
                  ["Reporter email", r.reporter.email],
                  ["Owner of the item", r.target_owner ? <Link key="o" href={`/users/${r.target_owner.user_id}`} className="text-primary hover:underline">{r.target_owner.name}</Link> : "—"],
                  ["Owner email", r.target_owner?.email ?? "—"],
                  ["Handled", dateTime(r.handled_at)],
                ]}
              />
            </CardBody>
          </Card>
        }
      />
    </>
  );
}
