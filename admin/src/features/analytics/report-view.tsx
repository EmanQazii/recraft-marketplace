"use client";

import { ArrowDownRight, ArrowUpRight, Download, FileText, Minus } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { buttonClass } from "@/components/ui/button";
import { Card, CardBody, CardHeader } from "@/components/ui/card";
import { Input } from "@/components/ui/field";
import { Tabs } from "@/components/ui/filters";
import { PageHeader } from "@/components/ui/page-header";
import { ErrorState, Skeleton } from "@/components/ui/states";
import { toSearch } from "@/lib/api/client";
import type { AnalyticsMetric, AnalyticsReport, AnalyticsReportInfo, AnalyticsTable } from "@/lib/api/types";
import { cn } from "@/lib/cn";
import { useApi } from "@/lib/hooks/use-api";
import { useUrlState } from "@/lib/hooks/use-url-state";
import { BarChart } from "./bar-chart";
import { change, changeText, periodText, presetPeriod, RANGES, type Range, todayPk, value } from "./format";

const SHORT_ROWS = 10;

/** One analytics report: period controls, measures, charts and tables, with CSV and PDF downloads. */
export function ReportView({ reportKey }: { reportKey: string }) {
  const { values, set } = useUrlState({ range: "30d", start: "", end: "" });
  const range = (RANGES.some((r) => r.value === values.range) ? values.range : "30d") as Range;
  const preset = presetPeriod(range);
  const today = todayPk();
  const custom = { start: values.start || preset?.start || today, end: values.end || today };
  const period = preset ?? custom;
  const query = { start: period.start, end: period.end };

  const index = useApi<AnalyticsReportInfo[]>("/admin/analytics");
  const q = useApi<AnalyticsReport>(`/admin/analytics/${reportKey}`, query);
  const r = q.data?.key === reportKey ? q.data : undefined;
  const download = (format: "csv" | "pdf") => `/api/proxy/admin/analytics/${reportKey}/export${toSearch({ ...query, format })}`;
  const keep = toSearch({ range: values.range === "30d" ? undefined : values.range, start: values.start, end: values.end });

  return (
    <>
      <PageHeader
        title={r?.title ?? index.data?.find((i) => i.key === reportKey)?.title ?? "Analytics"}
        description={r?.description ?? "Loading the report…"}
        actions={
          <>
            <a href={download("csv")} download className={buttonClass("secondary", "md", "bg-surface text-text hover:bg-surface-2")}>
              <Download className="size-4" aria-hidden /> Download CSV
            </a>
            <a href={download("pdf")} download className={buttonClass("primary")}>
              <FileText className="size-4" aria-hidden /> Download PDF
            </a>
          </>
        }
      />

      <nav aria-label="Analytics reports" className="-mx-1 mb-5 overflow-x-auto pb-1">
        <ul className="flex w-max gap-1.5 px-1">
          {(index.data ?? []).map((i) => {
            const active = i.key === reportKey;
            return (
              <li key={i.key}>
                <Link
                  href={`/analytics${i.key === "overview" ? "" : `/${i.key}`}${keep}`}
                  aria-current={active ? "page" : undefined}
                  className={cn(
                    "inline-flex h-9 items-center rounded-full px-4 text-sm font-medium whitespace-nowrap transition-colors",
                    active ? "bg-ink text-bg" : "bg-ink-line text-ink hover:bg-surface hover:text-text",
                  )}
                >
                  {i.title}
                </Link>
              </li>
            );
          })}
        </ul>
      </nav>

      <Card className="mb-6">
        <div className="flex flex-col gap-3 px-5 py-4 sm:px-6 lg:flex-row lg:items-center">
          <Tabs<Range> value={range} options={RANGES} onChange={(v) => set({ range: v, start: "", end: "" })} />
          {range === "custom" ? (
            <div className="flex flex-wrap items-center gap-2 text-sm text-muted">
              <label className="flex items-center gap-2">
                From
                <Input type="date" value={custom.start} max={custom.end} onChange={(e) => e.target.value && set({ start: e.target.value })} className="h-10 w-40" />
              </label>
              <label className="flex items-center gap-2">
                to
                <Input type="date" value={custom.end} min={custom.start} max={today} onChange={(e) => e.target.value && set({ end: e.target.value })} className="h-10 w-40" />
              </label>
            </div>
          ) : null}
          <p className="text-sm text-muted lg:ml-auto lg:text-right">
            {r ? (
              <>
                <span className="text-text">{periodText(r.period.start, r.period.end)}</span>
                <span className="block text-[13px] text-subtle">
                  compared with {periodText(r.period.previous_start, r.period.previous_end)}, Pakistan time
                </span>
              </>
            ) : (
              periodText(period.start, period.end)
            )}
          </p>
        </div>
      </Card>

      {q.error && !r ? (
        <Card>
          <ErrorState error={q.error} onRetry={() => q.refetch()} />
        </Card>
      ) : !r ? (
        <Loading />
      ) : (
        <div className={cn("transition-opacity", q.isFetching && "opacity-60")}>
          <section aria-label="Summary" className="grid grid-cols-2 gap-3 sm:gap-4 xl:grid-cols-4">
            {r.metrics.map((m) => (
              <MetricTile key={m.key} m={m} />
            ))}
          </section>

          {r.series.map((s) => (
            <Card key={s.key} className="mt-6">
              <CardHeader title={s.title} subtitle={`By ${r.period.interval}`} />
              <CardBody>
                <BarChart series={s} interval={r.period.interval} />
              </CardBody>
            </Card>
          ))}

          <div className="mt-6 grid grid-cols-1 gap-6 xl:grid-cols-2">
            {fullWidth(r.tables).map((wide, i) => (
              <ReportTable key={r.tables[i].key} t={r.tables[i]} wide={wide} />
            ))}
          </div>

          {r.notes?.length ? (
            <Card className="mt-6">
              <CardHeader title="How these numbers are counted" />
              <CardBody>
                <ul className="max-w-3xl list-disc space-y-2 pl-5 text-sm leading-relaxed text-muted">
                  {r.notes.map((n) => (
                    <li key={n}>{n}</li>
                  ))}
                </ul>
              </CardBody>
            </Card>
          ) : null}
        </div>
      )}
    </>
  );
}

/**
 * Wide tables (5 or more columns) take the whole row; narrow ones sit in pairs, and a narrow
 * table left without a partner takes the whole row too, so no half row stays empty.
 */
function fullWidth(tables: AnalyticsTable[]): boolean[] {
  const wide = tables.map((t) => t.columns.length >= 5);
  const out = [...wide];
  for (let i = 0; i < tables.length; i++) {
    if (wide[i]) continue;
    if (i + 1 < tables.length && !wide[i + 1]) {
      i++; // paired with the next one
      continue;
    }
    out[i] = true;
  }
  return out;
}

function MetricTile({ m }: { m: AnalyticsMetric }) {
  const pct = m.compared === false ? null : change(m.value, m.previous);
  const Arrow = pct === null || pct === 0 ? Minus : pct > 0 ? ArrowUpRight : ArrowDownRight;
  return (
    <Card className="flex flex-col p-4 sm:p-5">
      <p className="text-sm text-muted">{m.label}</p>
      <p className="mt-2 font-display text-[22px] leading-none tabular-nums [font-stretch:115%] sm:text-[30px]">{value(m.value, m.unit)}</p>
      <p className="mt-3 flex items-center gap-1.5 text-[13px] text-subtle">
        {m.compared === false ? null : <Arrow className="size-4 shrink-0" aria-hidden />}
        {changeText(m)}
      </p>
      {m.hint ? <p className="mt-1 text-[13px] text-subtle">{m.hint}</p> : null}
    </Card>
  );
}

function ReportTable({ t, wide }: { t: AnalyticsTable; wide: boolean }) {
  const [all, setAll] = useState(false);
  const rows = all ? t.rows : t.rows.slice(0, SHORT_ROWS);
  return (
    <Card className={cn("min-w-0", wide && "xl:col-span-2")}>
      <CardHeader title={t.title} subtitle={t.note ?? undefined} />
      {t.rows.length === 0 ? (
        <CardBody>
          <p className="text-sm text-subtle">Nothing in this period.</p>
        </CardBody>
      ) : (
        <div className="overflow-x-auto px-3 pt-2 pb-4">
          <table className="w-full border-separate border-spacing-0 text-sm">
            <thead>
              <tr className="text-[13px] text-subtle">
                {t.columns.map((c) => (
                  <th key={c.key} scope="col" className={cn("px-3 py-2 font-normal whitespace-nowrap", c.unit === "text" ? "text-left" : "text-right")}>
                    {c.label}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((row, i) => (
                <tr key={i} className="hover:bg-surface-2">
                  {t.columns.map((c, j) => (
                    <td
                      key={c.key}
                      className={cn(
                        "border-t border-border px-3 py-2.5",
                        c.unit === "text" ? "text-left" : "text-right tabular-nums",
                        c.key !== "reason" && "whitespace-nowrap",
                        j === 0 && "font-medium",
                        c.key === "reason" && "min-w-64",
                      )}
                    >
                      {value(row[c.key], c.unit)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
          {t.rows.length > SHORT_ROWS ? (
            <button type="button" onClick={() => setAll((a) => !a)} className="mt-3 ml-3 text-sm text-primary hover:underline">
              {all ? "Show fewer" : `Show all ${t.rows.length}`}
            </button>
          ) : null}
        </div>
      )}
    </Card>
  );
}

function Loading() {
  return (
    <>
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {Array.from({ length: 4 }).map((_, i) => (
          <Skeleton key={i} className="h-36 bg-surface" />
        ))}
      </div>
      <Skeleton className="mt-6 h-80 bg-surface" />
    </>
  );
}
