"use client";

import { ChevronDown, Save, Undo2 } from "lucide-react";
import { useMemo, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { cn } from "@/lib/cn";
import { Input, Switch, Textarea } from "@/components/ui/field";
import { SearchBox } from "@/components/ui/filters";
import { PageHeader } from "@/components/ui/page-header";
import { ErrorState, Skeleton } from "@/components/ui/states";
import { ApiError } from "@/lib/api/client";
import type { Setting } from "@/lib/api/types";
import { ago, dateTime, label } from "@/lib/format";
import { ALWAYS, api, useAction, useApi } from "@/lib/hooks/use-api";

/** Settings grouped by key prefix, so related limits sit together. */
const GROUPS: [string, RegExp][] = [
  ["ReCraft income", /^commission_/],
  ["Orders", /^(order_|max_open_orders|fee_revision|noshow)/],
  ["Requests, quotes and public jobs", /^(request_|quote_|max_open_requests|open_job)/],
  ["Jobs", /^job_/],
  ["Disputes", /^dispute_/],
  ["Transport and delivery", /^(transport|delivery|platform_)/],
  ["Ranking", /^rank_/],
  ["Plan engine", /^(thickness|edge|default_kerf|tile_|savings|grain)/],
];

function groupOf(key: string): string {
  return GROUPS.find(([, re]) => re.test(key))?.[0] ?? "Other";
}

export default function SettingsPage() {
  const q = useApi<Setting[]>("/admin/settings");
  const [filter, setFilter] = useState("");
  const groups = useMemo(() => {
    const out = new Map<string, Setting[]>();
    for (const s of q.data ?? []) {
      if (filter && !`${s.key} ${s.description ?? ""}`.toLowerCase().includes(filter.toLowerCase())) continue;
      const g = groupOf(s.key);
      out.set(g, [...(out.get(g) ?? []), s]);
    }
    return [...out.entries()].sort(([a], [b]) => (a === "Other" ? 1 : b === "Other" ? -1 : a.localeCompare(b)));
  }, [q.data, filter]);

  return (
    <>
      <PageHeader title="Platform settings" description="Limits and timings the platform uses. Changes apply at once and are written to the activity log." actions={<SearchBox value={filter} onChange={setFilter} placeholder="Find a setting" />} />
      {q.error ? (
        <Card>
          <ErrorState error={q.error} onRetry={() => q.refetch()} />
        </Card>
      ) : !q.data ? (
        <Skeleton className="h-96 bg-surface" />
      ) : (
        <div className="space-y-3">
          {groups.map(([group, settings], i) => (
            <Card key={group} className="overflow-hidden">
              <details open={filter ? true : i === 0} className="group/g">
                <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-4 hover:bg-surface-2/60 sm:px-6 [&::-webkit-details-marker]:hidden">
                  <h2 className="font-display text-base text-text">{group}</h2>
                  <span className="flex items-center gap-3 text-[13px] text-subtle">
                    {settings.length} setting{settings.length === 1 ? "" : "s"}
                    <ChevronDown className="size-4 transition-transform group-open/g:rotate-180" aria-hidden />
                  </span>
                </summary>
                <ul className="divide-y divide-border border-t border-border">
                  {settings.map((s) => (
                    <SettingRow key={s.key} setting={s} />
                  ))}
                </ul>
              </details>
            </Card>
          ))}
          {!groups.length ? <p className="text-sm text-ink-muted">No settings match “{filter}”.</p> : null}
        </div>
      )}
    </>
  );
}

/** "order_expiry_hours" -> "Order expiry hours". */
function sentence(key: string) {
  const s = key.replace(/_/g, " ");
  return s.charAt(0).toUpperCase() + s.slice(1);
}

function SettingRow({ setting }: { setting: Setting }) {
  const kind = typeof setting.value === "boolean" ? "bool" : typeof setting.value === "number" ? "number" : typeof setting.value === "string" ? "text" : "json";
  const initial = kind === "json" ? JSON.stringify(setting.value, null, 2) : String(setting.value);
  const [draft, setDraft] = useState(initial);
  const [error, setError] = useState<string | null>(null);
  const save = useAction((value: unknown) => api<Setting>(`/admin/settings/${encodeURIComponent(setting.key)}`, { method: "PUT", body: { value } }), {
    success: `Saved ${label(setting.key)}.`,
    invalidate: ["/admin/settings", ...ALWAYS],
  });
  const dirty = draft !== initial;

  function parse(): unknown {
    if (kind === "bool") return draft === "true";
    if (kind === "number") {
      const n = Number(draft);
      if (draft.trim() === "" || Number.isNaN(n)) throw new Error("Enter a number.");
      return n;
    }
    if (kind === "json") {
      try {
        return JSON.parse(draft);
      } catch {
        throw new Error("This is not valid JSON.");
      }
    }
    return draft;
  }

  async function submit() {
    setError(null);
    try {
      await save.mutateAsync(parse());
    } catch (e) {
      setError(e instanceof ApiError ? e.message : (e as Error).message);
    }
  }

  return (
    <li className={cn("grid gap-3 px-5 py-4 transition-colors sm:px-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,340px)] lg:gap-8", dirty && "bg-primary-soft")}>
      <div className="min-w-0">
        <p className="flex items-center gap-2 text-sm font-medium text-text">
          {dirty ? <span className="size-2 shrink-0 rounded-full bg-primary" aria-label="Not saved" /> : null}
          {sentence(setting.key)}
        </p>
        {setting.description ? <p className="mt-1 max-w-prose text-sm text-muted">{setting.description}</p> : null}
        <p className="mt-1.5 text-xs text-subtle">
          <code className="break-all">{setting.key}</code>
          <span title={dateTime(setting.updated_at)}>, changed {ago(setting.updated_at)}</span>
        </p>
      </div>
      <div className="space-y-2">
        {kind === "bool" ? (
          <Switch label={draft === "true" ? "On" : "Off"} checked={draft === "true"} onChange={(v) => setDraft(String(v))} />
        ) : kind === "json" ? (
          <Textarea value={draft} onChange={(e) => setDraft(e.target.value)} className="min-h-32 font-mono text-xs" spellCheck={false} invalid={!!error} />
        ) : (
          <Input value={draft} inputMode={kind === "number" ? "decimal" : undefined} onChange={(e) => setDraft(e.target.value)} invalid={!!error} />
        )}
        {error ? <p className="text-[13px] text-danger" role="alert">{error}</p> : null}
        {dirty ? (
          <div className="flex gap-2">
            <Button size="sm" variant="primary" icon={<Save className="size-4" />} loading={save.isPending} onClick={submit}>
              Save
            </Button>
            <Button size="sm" variant="ghost" icon={<Undo2 className="size-4" />} onClick={() => { setDraft(initial); setError(null); }}>
              Undo
            </Button>
          </div>
        ) : null}
      </div>
    </li>
  );
}
