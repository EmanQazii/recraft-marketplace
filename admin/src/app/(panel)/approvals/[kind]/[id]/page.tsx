"use client";

import { Check, Pause, Play, X } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { coords, PinMap } from "@/components/map/pin-map";
import { ActionButtons, type ActionSpec } from "@/components/ui/actions";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminProfile, CraftsmanProfile, SellerProfile } from "@/lib/api/types";
import { dateTime, km, rs } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";
import { useTemplateCategories } from "@/lib/hooks/use-reference";

export default function ProfileDetailPage({ params }: { params: Promise<{ kind: "seller" | "craftsman"; id: string }> }) {
  const { kind, id } = use(params);
  const path = `/admin/profiles/${kind}/${id}`;
  const q = useApi<AdminProfile>(path);
  const categories = useTemplateCategories();
  const act = useAction(
    ({ action, text }: { action: string; text: string | null }) =>
      api<AdminProfile>(`${path}/${action}`, { method: "POST", body: action === "approve" || action === "unsuspend" ? { note: text } : { reason: text } }),
    { success: (p) => `Profile is now ${p.profile.status}.`, invalidate: ["/admin/approvals", "/admin/profiles", "/admin/users", ...ALWAYS] },
  );

  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const { owner, profile, portfolio_item_count } = q.data;
  const isCraftsman = kind === "craftsman";
  const c = profile as CraftsmanProfile;
  const s = profile as SellerProfile;
  const name = isCraftsman ? c.display_name : s.business_name;
  const run = (action: string) => (text: string | null) => act.mutateAsync({ action, text });

  const actions: ActionSpec[] = [];
  if (profile.status === "pending") {
    actions.push({ key: "approve", label: "Approve", mode: "confirm", variant: "primary", icon: <Check className="size-4" />, title: `Approve ${name}?`, description: "They can trade on ReCraft straight away.", run: run("approve") });
  }
  if (profile.status === "pending") {
    actions.push({ key: "reject", label: "Reject", mode: "reason", variant: "danger", icon: <X className="size-4" />, title: `Reject ${name}?`, description: "Tell them what to fix; they can submit again.", run: run("reject") });
  }
  if (profile.status === "approved") {
    actions.push({ key: "suspend", label: "Suspend", mode: "reason", variant: "danger", icon: <Pause className="size-4" />, title: `Suspend ${name}?`, description: "Their listings or services stop showing until you lift it.", run: run("suspend") });
  }
  if (profile.status === "suspended") {
    actions.push({ key: "unsuspend", label: "Lift suspension", mode: "confirm", variant: "primary", icon: <Play className="size-4" />, run: run("unsuspend") });
  }

  return (
    <>
      <PageHeader
        back={{ href: "/approvals", label: "Provider approvals" }}
        title={name}
        meta={
          <>
            <Badge tone={isCraftsman ? "accent" : "info"}>{isCraftsman ? "Craftsman" : "Seller"}</Badge>
            <StatusBadge status={profile.status} />
            {!owner.is_active ? <Badge tone="negative">Account deactivated</Badge> : null}
          </>
        }
        actions={<ActionButtons actions={actions} />}
      />
      <DetailGrid
        main={
          <>
            {profile.missing_for_approval?.length ? (
              <Notice title="Missing before approval">{profile.missing_for_approval.join(" · ")}</Notice>
            ) : null}
            {profile.rejection_reason ? <Notice tone="danger" title="Last rejection reason">{profile.rejection_reason}</Notice> : null}
            {profile.suspended_reason ? <Notice tone="danger" title="Suspended because">{profile.suspended_reason}</Notice> : null}
            <Card>
              <CardHeader title="Profile" />
              <CardBody>
                <KeyValue
                  items={[
                    [isCraftsman ? "Display name" : "Business name", name],
                    ["City", profile.city],
                    ["Address", profile.address_text],
                    ["Submitted", dateTime(profile.submitted_at)],
                    ["Reviewed", dateTime(profile.reviewed_at)],
                    ...(isCraftsman
                      ? ([
                          ["Experience", c.years_experience != null ? `${c.years_experience} years` : "—"],
                          ["Taking work", c.is_available ? "Yes" : "No"],
                          ["Rating", c.rating_avg != null ? `${c.rating_avg.toFixed(1)} ★ (${c.rating_count})` : "No reviews yet"],
                          ["Portfolio items", <Link key="p" className="text-primary hover:underline" href={`/portfolio?craftsman_id=${c.id}&status=`}>{portfolio_item_count}</Link>],
                        ] as [string, React.ReactNode][])
                      : []),
                  ]}
                />
                {isCraftsman && c.bio ? <p className="mt-4 text-sm whitespace-pre-line text-text">{c.bio}</p> : null}
                {isCraftsman ? (
                  <div className="mt-4">
                    <p className="mb-1.5 text-xs font-medium text-subtle">Specializations</p>
                    <div className="flex flex-wrap gap-1.5">
                      {c.skill_category_ids?.length ? c.skill_category_ids.map((sid) => <Badge key={sid}>{categories.name(sid)}</Badge>) : <span className="text-sm text-muted">None chosen</span>}
                    </div>
                  </div>
                ) : null}
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Delivery" />
              <CardBody>
                <KeyValue
                  columns={3}
                  items={[
                    ["Offers delivery", profile.offers_delivery ? "Yes" : "No"],
                    ["Radius", profile.offers_delivery ? km(profile.delivery_radius_km) : "—"],
                    ["Fee", profile.offers_delivery ? `${rs(profile.delivery_base_fee)} + ${rs(profile.delivery_fee_per_km)}/km` : "—"],
                  ]}
                />
              </CardBody>
            </Card>
          </>
        }
        side={
          <>
            <Card>
              <CardHeader title="Owner" />
              <CardBody>
                <KeyValue
                  columns={1}
                  items={[
                    ["Name", <Link key="u" href={`/users/${owner.id}`} className="text-primary hover:underline">{owner.full_name}</Link>],
                    ["Email", owner.email],
                    ["Phone", owner.phone],
                  ]}
                />
              </CardBody>
            </Card>
            <Card>
              <CardHeader title={isCraftsman ? "Workshop pin" : "Pickup pin"} subtitle={coords(profile.location)} />
              <CardBody>
                <PinMap points={[profile.location ? { ...profile.location, label: name } : null]} />
              </CardBody>
            </Card>
          </>
        }
      />
    </>
  );
}
