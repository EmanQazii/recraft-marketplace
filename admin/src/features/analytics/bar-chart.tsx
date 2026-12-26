"use client";

import { useState } from "react";

import type { AnalyticsSeries } from "@/lib/api/types";
import { cn } from "@/lib/cn";
import { axis, bucket, value } from "./format";

/** Series colours that read on the olive card: turmeric, sky, leaf. */
export const LINE_FILL = ["bg-primary", "bg-info-fill", "bg-success-fill"];

/**
 * Grouped bars per day or month. Built from plain boxes so it stays sharp at any width;
 * hovering a column shows its numbers, and "Show the numbers" opens the same data as a table
 * for keyboards and screen readers.
 */
export function BarChart({ series, interval }: { series: AnalyticsSeries; interval: string }) {
  const [hover, setHover] = useState<number | null>(null);
  const [table, setTable] = useState(false);
  const points = series.points;
  const peak = Math.max(0, ...points.flatMap((p) => series.lines.map((l) => p.values[l.key] ?? 0)));
  const step = Math.max(1, Math.ceil(points.length / 8));
  const total = (key: string) => points.reduce((a, p) => a + (p.values[key] ?? 0), 0);

  return (
    <div>
      <div className="mb-4 flex flex-wrap items-center gap-x-5 gap-y-2 text-sm">
        {series.lines.map((l, i) => (
          <span key={l.key} className="inline-flex items-center gap-2 text-muted">
            <span className={cn("size-2.5 rounded-[3px]", LINE_FILL[i % LINE_FILL.length])} aria-hidden />
            {l.label}
            <span className="font-medium text-text tabular-nums">{value(total(l.key), series.unit)}</span>
          </span>
        ))}
      </div>

      <div className="flex gap-2" aria-hidden>
        <div className="flex h-52 w-12 shrink-0 flex-col sm:w-14 justify-between text-right text-[12px] text-subtle tabular-nums">
          <span>{peak ? axis(peak, series.unit) : ""}</span>
          <span>{peak ? axis(peak / 2, series.unit) : ""}</span>
          <span>0</span>
        </div>
        <div className="relative min-w-0 flex-1">
          <div className="pointer-events-none absolute inset-x-0 top-0 h-52">
            {[0, 50, 100].map((t) => (
              <div key={t} className="absolute inset-x-0 border-t border-border" style={{ top: `${t}%` }} />
            ))}
          </div>
          <div className="relative flex h-52 items-end" onMouseLeave={() => setHover(null)}>
            {points.map((p, i) => (
              <div key={p.bucket} className="relative flex h-full min-w-0 flex-1 items-end justify-center gap-px px-[1px]" onMouseEnter={() => setHover(i)}>
                {hover === i ? <div className="absolute inset-0 rounded-[6px] bg-surface-2/70" /> : null}
                {series.lines.map((l, j) => {
                  const v = p.values[l.key] ?? 0;
                  return (
                    <div
                      key={l.key}
                      className={cn("relative max-w-4 flex-1 rounded-t-[3px]", LINE_FILL[j % LINE_FILL.length])}
                      style={{ height: peak && v > 0 ? `max(${(v / peak) * 100}%, 2px)` : 0 }}
                    />
                  );
                })}
                {hover === i ? (
                  <div
                    className={cn(
                      "absolute bottom-full z-10 mb-2 w-max max-w-56 rounded-[10px] bg-field px-3 py-2 text-[13px] shadow-pop",
                      i < points.length / 2 ? "left-0" : "right-0",
                    )}
                  >
                    <p className="font-medium text-text">{bucket(p.bucket, interval)}</p>
                    {series.lines.map((l, j) => (
                      <p key={l.key} className="mt-0.5 flex items-center gap-2 text-muted">
                        <span className={cn("size-2 rounded-[2px]", LINE_FILL[j % LINE_FILL.length])} />
                        {l.label}: <span className="text-text tabular-nums">{value(p.values[l.key] ?? 0, series.unit)}</span>
                      </p>
                    ))}
                  </div>
                ) : null}
              </div>
            ))}
            {!peak ? <p className="absolute inset-0 grid place-items-center text-sm text-subtle">Nothing in this period</p> : null}
          </div>
          <div className="mt-2 flex text-[12px] text-subtle">
            {points.map((p, i) => (
              <span key={p.bucket} className={cn("min-w-0 flex-1 overflow-visible text-center whitespace-nowrap", (i / step) % 2 === 1 && "max-sm:invisible")}>
                {i % step === 0 ? bucket(p.bucket, interval) : ""}
              </span>
            ))}
          </div>
        </div>
      </div>

      <button type="button" onClick={() => setTable((t) => !t)} aria-expanded={table} className="mt-4 text-sm text-primary hover:underline">
        {table ? "Hide the numbers" : "Show the numbers"}
      </button>
      {table ? (
        <div className="mt-3 max-h-80 overflow-auto rounded-[var(--radius-panel)] bg-surface-2">
          <table className="w-full text-sm">
            <caption className="sr-only">{series.title}</caption>
            <thead className="sticky top-0 bg-surface-2 text-[13px] text-subtle">
              <tr>
                <th scope="col" className="px-4 py-2 text-left font-normal">{interval === "month" ? "Month" : "Day"}</th>
                {series.lines.map((l) => (
                  <th key={l.key} scope="col" className="px-4 py-2 text-right font-normal">{l.label}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {points.map((p) => (
                <tr key={p.bucket} className="border-t border-border">
                  <th scope="row" className="px-4 py-1.5 text-left font-normal text-muted">{bucket(p.bucket, interval)}</th>
                  {series.lines.map((l) => (
                    <td key={l.key} className="px-4 py-1.5 text-right tabular-nums">{value(p.values[l.key] ?? 0, series.unit)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </div>
  );
}
