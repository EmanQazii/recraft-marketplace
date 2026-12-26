"use client";

import Link from "next/link";

import { cn } from "@/lib/cn";
import { EmptyState, ErrorState, Skeleton } from "./states";

export type Column<T> = {
  key: string;
  header: React.ReactNode;
  cell: (row: T) => React.ReactNode;
  className?: string;
  /** Hidden from the phone card view (secondary detail). */
  hideOnMobile?: boolean;
  /** Shown as the card's title on phones. */
  primary?: boolean;
};

/**
 * A list for every queue: a table from 768 px, stacked cards below. Rows open their detail
 * page when rowHref is given.
 */
export function DataTable<T>({
  columns,
  rows,
  rowKey,
  rowHref,
  loading,
  error,
  onRetry,
  empty,
}: {
  columns: Column<T>[];
  rows: T[] | undefined;
  rowKey: (row: T) => string | number;
  rowHref?: (row: T) => string;
  loading?: boolean;
  error?: unknown;
  onRetry?: () => void;
  empty: { title: string; message?: string };
}) {
  if (error) return <ErrorState error={error} onRetry={onRetry} />;
  if (loading && !rows) {
    return (
      <div className="space-y-2 px-5 pb-5 sm:px-6">
        {Array.from({ length: 6 }).map((_, i) => (
          <Skeleton key={i} className="h-12 w-full" />
        ))}
      </div>
    );
  }
  if (!rows?.length) return <EmptyState title={empty.title} message={empty.message} />;

  const primary = columns.find((c) => c.primary) ?? columns[0];
  return (
    <>
      <div className="hidden overflow-x-auto px-3 pb-2 md:block">
        <table className="w-full border-separate border-spacing-0 text-left text-sm">
          <thead>
            <tr className="text-[13px] text-subtle">
              {columns.map((c) => (
                <th key={c.key} scope="col" className={cn("bg-surface-2 px-3 py-2.5 font-medium first:rounded-l-[var(--radius-panel)] first:pl-4 last:rounded-r-[var(--radius-panel)] last:pr-4", c.className)}>
                  {c.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className={cn(loading && "opacity-60")}>
            {rows.map((row) => {
              const href = rowHref?.(row);
              return (
                <tr key={rowKey(row)} className={cn(href && "group cursor-pointer")}>
                  {columns.map((c, i) => (
                    <td key={c.key} className={cn("border-b border-border px-3 py-3.5 align-middle transition-colors first:pl-4 last:pr-4 [tr:last-child_&]:border-b-0", href && "group-hover:bg-surface-2 first:group-hover:rounded-l-[var(--radius-panel)] last:group-hover:rounded-r-[var(--radius-panel)]", c.className)}>
                      {href && i === 0 ? (
                        <Link href={href} className="font-medium text-text group-hover:text-primary after:absolute after:inset-0 relative focus-visible:outline-none focus-visible:after:rounded-[var(--radius-panel)] focus-visible:after:ring-2 focus-visible:after:ring-primary">
                          {c.cell(row)}
                        </Link>
                      ) : (
                        c.cell(row)
                      )}
                    </td>
                  ))}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
      <ul className={cn("space-y-2 px-3 pb-3 md:hidden", loading && "opacity-60")}>
        {rows.map((row) => {
          const href = rowHref?.(row);
          const body = (
            <div className="space-y-2.5 rounded-[var(--radius-panel)] bg-surface-2 px-4 py-3.5">
              <div className="font-medium text-text">{primary.cell(row)}</div>
              <dl className="grid grid-cols-2 gap-x-4 gap-y-2">
                {columns
                  .filter((c) => c !== primary && !c.hideOnMobile)
                  .map((c) => (
                    <div key={c.key} className="min-w-0">
                      <dt className="text-xs text-subtle">{c.header}</dt>
                      <dd className="truncate text-sm text-text">{c.cell(row)}</dd>
                    </div>
                  ))}
              </dl>
            </div>
          );
          return (
            <li key={rowKey(row)}>
              {href ? (
                <Link href={href} className="block rounded-[var(--radius-panel)] transition-[filter] hover:brightness-110 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary">
                  {body}
                </Link>
              ) : (
                body
              )}
            </li>
          );
        })}
      </ul>
    </>
  );
}
