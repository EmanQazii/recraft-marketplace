"use client";

import { Check, Pause, Play, X } from "lucide-react";
import Link from "next/link";
import { use } from "react";

import { coords, PinMap } from "@/components/map/pin-map";
import { ActionButtons, type ActionSpec } from "@/components/ui/actions";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue, Panel } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminProfile, CraftsmanProfile, SellerProfile } from "@/lib/api/types";
import { ago, dateTime, km, rs } from "@/lib/format";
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

  const decisionText: Record<string, string> = {
    pending: profile.missing_for_approval?.length ? "Some details are still missing; see the note on the left." : "Everything needed is filled in. Check the details and the pin, then decide.",
    approved: `Approved${profile.reviewed_at ? ` ${ago(profile.reviewed_at)}` : ""}. They can trade on ReCraft.`,
    rejected: "Rejected. They can fix the profile and submit again.",
    suspended: "Suspended. Their listings and services are hidden.",
  };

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
      />
      <DetailGrid
        main={
          <>
            {profile.missing_for_approval?.length ? (
              <Notice title="Missing before approval">{profile.missing_for_approval.join(", ")}</Notice>
            ) : null}
            {profile.rejection_reason ? <Notice tone="danger" title="Last rejection reason">{profile.rejection_reason}</Notice> : null}
            {profile.suspended_reason ? <Notice tone="danger" title="Suspended because">{profile.suspended_reason}</Notice> : null}
            <Card>
              <CardBody className="grid grid-cols-2 gap-2 pt-5 sm:grid-cols-4">
                <Fact label="City" value={profile.city ?? "—"} />
                <Fact label="Submitted" value={profile.submitted_at ? ago(profile.submitted_at) : "Not yet"} title={dateTime(profile.submitted_at)} />
                {isCraftsman ? (
                  <>
                    <Fact label="Experience" value={c.years_experience != null ? `${c.years_experience} years` : "—"} />
                    <Fact label="Rating" value={c.rating_avg != null ? `${c.rating_avg.toFixed(1)} of 5` : "No reviews"} hint={c.rating_count ? `${c.rating_count} reviews` : undefined} />
                  </>
                ) : (
                  <>
                    <Fact label="Delivery" value={profile.offers_delivery ? "Offers delivery" : "Pickup only"} hint={profile.offers_delivery ? `Up to ${km(profile.delivery_radius_km)}` : undefined} />
                    <Fact label="Reviewed" value={profile.reviewed_at ? ago(profile.reviewed_at) : "Not yet"} title={dateTime(profile.reviewed_at)} />
                  </>
                )}
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Profile" />
              <CardBody className="space-y-5">
                <KeyValue
                  items={[
                    [isCraftsman ? "Display name" : "Business name", name],
                    ["Address", profile.address_text],
                    ...(isCraftsman
                      ? ([
                          ["Taking work", c.is_available ? "Yes" : "No"],
                          ["Portfolio items", <Link key="p" className="text-primary hover:underline" href={`/portfolio?craftsman_id=${c.id}&status=`}>{portfolio_item_count}</Link>],
                          ["Reviewed", dateTime(profile.reviewed_at)],
                        ] as [string, React.ReactNode][])
                      : []),
                  ]}
                />
                {isCraftsman && c.bio ? (
                  <div>
                    <p className="mb-1.5 text-[13px] text-subtle">About</p>
                    <p className="max-w-prose text-sm leading-relaxed whitespace-pre-line text-text">{c.bio}</p>
                  </div>
                ) : null}
                {isCraftsman ? (
                  <div>
                    <p className="mb-2 text-[13px] text-subtle">Specializations</p>
                    <div className="flex flex-wrap gap-1.5">
                      {c.skill_category_ids?.length ? c.skill_category_ids.map((sid) => <Badge key={sid}>{categories.name(sid)}</Badge>) : <span className="text-sm text-muted">None chosen</span>}
                    </div>
                  </div>
                ) : null}
                {profile.offers_delivery ? (
                  <Panel title="Own delivery">
                    <KeyValue
                      columns={3}
                      items={[
                        ["Radius", km(profile.delivery_radius_km)],
                        ["Base fee", rs(profile.delivery_base_fee)],
                        ["Per km", rs(profile.delivery_fee_per_km)],
                      ]}
                    />
                  </Panel>
                ) : null}
              </CardBody>
            </Card>
            <Card>
              <CardHeader title={isCraftsman ? "Workshop pin" : "Pickup pin"} subtitle={coords(profile.location)} />
              <CardBody>
                <PinMap className="h-72" points={[profile.location ? { ...profile.location, label: name } : null]} />
              </CardBody>
            </Card>
          </>
        }
        side={
          <>
            <Card>
              <CardHeader title="Decision" subtitle={decisionText[profile.status] ?? undefined} />
              <CardBody>{actions.length ? <ActionButtons actions={actions} stretch /> : <p className="text-sm text-muted">No action available.</p>}</CardBody>
            </Card>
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
          </>
        }
      />
    </>
  );
}

function Fact({ label, value, hint, title }: { label: string; value: string; hint?: string; title?: string }) {
  return (
    <div className="rounded-[var(--radius-panel)] bg-surface-2 px-3.5 py-3" title={title}>
      <p className="text-[13px] text-subtle">{label}</p>
      <p className="mt-0.5 truncate font-medium text-text">{value}</p>
      {hint ? <p className="text-xs text-muted">{hint}</p> : null}
    </div>
  );
}
