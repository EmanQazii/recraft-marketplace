"use client";

import { EyeOff, Send } from "lucide-react";
import { use } from "react";

import { ActionButtons, type ActionSpec } from "@/components/ui/actions";
import { Badge, StatusBadge } from "@/components/ui/badge";
import { Card, CardBody, CardHeader, KeyValue } from "@/components/ui/card";
import { DetailGrid, DetailLoading, Notice } from "@/components/ui/detail";
import { PageHeader } from "@/components/ui/page-header";
import type { AdminTemplateDetail } from "@/lib/api/types";
import { dateTime, label, num, rs } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";

export default function TemplateDetailPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = use(params);
  const path = `/admin/templates/${id}`;
  const q = useApi<AdminTemplateDetail>(path);
  const act = useAction(
    ({ action, text }: { action: "publish" | "unpublish"; text: string | null }) =>
      api<AdminTemplateDetail>(`${path}/${action}`, { method: "POST", body: action === "publish" ? { note: text } : { reason: text } }),
    { success: (t) => (t.status === "published" ? "Template published." : "Template moved back to draft."), invalidate: ["/admin/templates", ...ALWAYS] },
  );
  if (!q.data) return <DetailLoading error={q.error} onRetry={() => q.refetch()} />;
  const t = q.data;

  const actions: ActionSpec[] =
    t.status === "published"
      ? [{ key: "unpublish", label: "Unpublish", mode: "reason", variant: "danger", icon: <EyeOff className="size-4" />, title: `Unpublish ${t.title}?`, description: "Buyers stop seeing it and listings lose their link to it. It goes back to draft.", run: (x) => act.mutateAsync({ action: "unpublish", text: x }) }]
      : [{ key: "publish", label: "Publish", mode: "confirm", variant: "primary", icon: <Send className="size-4" />, title: `Publish ${t.title}?`, description: "Buyers can plan it straight away. Refresh listing links afterwards so materials point to it.", run: (x) => act.mutateAsync({ action: "publish", text: x }) }];

  return (
    <>
      <PageHeader
        back={{ href: "/templates", label: "Project templates" }}
        title={t.title}
        meta={
          <>
            <StatusBadge status={t.status} />
            <Badge>{t.category.name}</Badge>
            <Badge tone={t.difficulty === "hard" ? "negative" : t.difficulty === "medium" ? "waiting" : "positive"}>{label(t.difficulty)}</Badge>
          </>
        }
        actions={<ActionButtons actions={actions} />}
      />
      <DetailGrid
        main={
          <>
            {t.description ? (
              <Card>
                <CardHeader title="About" />
                <CardBody><p className="text-sm whitespace-pre-line text-text">{t.description}</p></CardBody>
              </Card>
            ) : null}
            <Card>
              <CardHeader title="Parts" subtitle={`${t.parts.length} cut part${t.parts.length === 1 ? "" : "s"}; sizes at the default parameters`} />
              <div className="overflow-x-auto">
                <table className="w-full min-w-[640px] text-sm">
                  <thead className="bg-surface-2 text-left text-[13px] text-subtle">
                    <tr>
                      <th className="px-5 py-2 font-medium">Part</th>
                      <th className="px-3 py-2 font-medium">Material</th>
                      <th className="px-3 py-2 font-medium">Qty</th>
                      <th className="px-3 py-2 font-medium">Default size</th>
                      <th className="px-3 py-2 font-medium">Formulas (L / W)</th>
                      <th className="px-5 py-2 font-medium">Min. grade</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-border">
                    {t.parts.map((p) => (
                      <tr key={p.key}>
                        <td className="px-5 py-2.5 text-text">
                          {p.name}
                          {p.grain_along_length ? <span className="ml-1.5 text-xs text-subtle">grain ↕</span> : null}
                        </td>
                        <td className="px-3 py-2.5 text-muted">
                          {p.material_category_name}
                          {p.allowed_material_types.length ? <span className="block text-xs">{p.allowed_material_types.map(label).join(", ")}</span> : null}
                        </td>
                        <td className="px-3 py-2.5">{p.quantity}</td>
                        <td className="px-3 py-2.5 whitespace-nowrap">{p.default_length_mm} × {p.default_width_mm} × {p.thickness_mm} mm</td>
                        <td className="px-3 py-2.5 font-mono text-xs text-muted">{p.length_formula}<br />{p.width_formula}</td>
                        <td className="px-5 py-2.5">{label(p.min_condition)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Card>
            <Card>
              <CardHeader title="Steps" />
              <CardBody>
                <ol className="list-decimal space-y-2 pl-5 text-sm text-text marker:text-subtle">
                  {t.steps.map((s, i) => <li key={i}>{s}</li>)}
                </ol>
              </CardBody>
            </Card>
            <Notice tone="info" title="Safety note">{t.safety_note}</Notice>
          </>
        }
        side={
          <>
            {t.cover_image_url ? (
              <Card className="overflow-hidden">
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img src={t.cover_image_url} alt={t.title} className="aspect-[4/3] w-full object-cover" />
                {t.cover_is_illustration ? <p className="px-4 py-2 text-xs text-muted">Illustration</p> : null}
              </Card>
            ) : null}
            <Card>
              <CardHeader title="Template" />
              <CardBody>
                <KeyValue
                  columns={1}
                  items={[
                    ["Slug", <span key="s" className="font-mono text-xs">{t.slug}</span>],
                    ["Est. hours", t.est_hours ?? "—"],
                    ["Tags", t.tags.length ? t.tags.join(", ") : "—"],
                    ["Updated", dateTime(t.updated_at)],
                    ["Source hash", <span key="h" className="font-mono text-xs break-all">{t.source_hash ?? "—"}</span>],
                  ]}
                />
              </CardBody>
            </Card>
            <Card>
              <CardHeader title="Parameters" subtitle="What buyers can change" />
              <ul className="mt-1 divide-y divide-border pb-2">
                {t.parameters.map((p) => (
                  <li key={p.key} className="px-5 py-2.5 text-sm">
                    <p className="text-text">{p.label} <span className="font-mono text-xs text-subtle">{p.key}</span></p>
                    <p className="text-xs text-muted">{num(p.min)}–{num(p.max)} {p.unit}, default {num(p.default)}, step {p.step}</p>
                  </li>
                ))}
                {!t.parameters.length ? <li className="px-5 py-3 text-sm text-muted">Fixed size.</li> : null}
              </ul>
            </Card>
            {t.extras.length ? (
              <Card>
                <CardHeader title="Bought separately" />
                <ul className="mt-1 divide-y divide-border pb-2">
                  {t.extras.map((x, i) => (
                    <li key={i} className="flex justify-between gap-3 px-5 py-2.5 text-sm">
                      <span className="text-text">{x.quantity} {x.unit ?? ""} {x.name}</span>
                      <span className="shrink-0 text-muted">{x.est_unit_price != null ? `${rs(x.est_unit_price)}${x.price_is_estimate ? " est." : ""}` : "No price"}</span>
                    </li>
                  ))}
                </ul>
                {t.estimate_note ? <p className="border-t border-border px-5 py-2 text-xs text-muted">{t.estimate_note}</p> : null}
              </Card>
            ) : null}
          </>
        }
      />
    </>
  );
}
