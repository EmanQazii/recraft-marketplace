"use client";

import { Ban, CheckCircle2 } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { ActionButtons } from "@/components/ui/actions";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminLog, AdminUser, Page } from "@/lib/api/types";
import { dateTime } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";
import { LogList } from "../../activity/log-list";

export default function UserDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const path = `/admin/users/${id}`;
  const q = useApi<AdminUser>(path);
  const logs = useApi<Page<AdminLog>>("/admin/logs", { entity_type: "user", entity_id: id, limit: 20 });
  const act = useAction(
    ({ action, text }: { action: "activate" | "deactivate"; text: string | null }) =>
      api<AdminUser>(`${path}/${action}`, { method: "POST", body: action === "activate" ? { note: text } : { reason: text } }),
    { success: (u) => (u.is_active ? "Account activated." : "Account deactivated."), invalidate: ["/admin/users", ...ALWAYS] },
  );
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const u = q.data;

  return (
    <>
      <PageHeader
        back={{ href: "/users", label: "Users" }}
        title={u.full_name}
        meta={
          <>
            <StatusBadge status={u.is_active ? "active" : "deactivated"} />
            {u.is_admin ? <Badge tone="accent">Admin</Badge> : null}
          </>
        }
        actions={
          <ActionButtons
            actions={
              u.is_admin
                ? []
                : u.is_active
                  ? [{ key: "deactivate", label: "Deactivate", mode: "reason", variant: "danger", icon: <Ban className="size-4" />, title: `Deactivate ${u.full_name}?`, description: "They are signed out everywhere and cannot sign in until you activate the account.", run: (t) => act.mutateAsync({ action: "deactivate", text: t }) }]
                  : [{ key: "activate", label: "Activate", mode: "confirm", variant: "primary", icon: <CheckCircle2 className="size-4" />, run: (t) => act.mutateAsync({ action: "activate", text: t }) }]
            }
          />
        }
      />
      <DetailGrid
        main={
          <Card>
            <CardHeader title="Admin actions on this account" />
            <LogList logs={logs.data?.items} loading={logs.isLoading} />
          </Card>
        }
        side={
          <Card>
            <CardHeader title="Account" />
            <CardBody>
              <KeyValue
                columns={1}
                items={[
                  ["Email", u.email],
                  ["Phone", u.phone],
                  ["Joined", dateTime(u.created_at)],
                  ["Last sign-in", dateTime(u.last_login_at)],
                  ["Seller profile", u.seller_status ? <StatusBadge key="s" status={u.seller_status} /> : "None"],
                  ["Craftsman profile", u.craftsman_status ? <StatusBadge key="c" status={u.craftsman_status} /> : "None"],
                  ["Conversations", <Link key="cv" href={`/conversations?user_id=${u.id}`} className="text-primary hover:underline">View chats</Link>],
                ]}
              />
            </CardBody>
          </Card>
        }
      />
    </>
  );
}
