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
      <div className="space-y-2 p-4">
        {Array.from({ length: 6 }).map((_, i) => (
          <Skeleton key={i} className="h-11 w-full" />
        ))}
      </div>
    );
  }
  if (!rows?.length) return <EmptyState title={empty.title} message={empty.message} />;

  const primary = columns.find((c) => c.primary) ?? columns[0];
  return (
    <>
      <div className="hidden overflow-x-auto md:block">
        <table className="w-full text-left text-sm">
          <thead>
            <tr className="border-b border-border text-xs tracking-wide text-subtle uppercase">
              {columns.map((c) => (
                <th key={c.key} scope="col" className={cn("px-4 py-2.5 font-medium", c.className)}>
                  {c.header}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className={cn(loading && "opacity-60")}>
            {rows.map((row) => {
              const href = rowHref?.(row);
              return (
                <tr key={rowKey(row)} className={cn("border-b border-border last:border-0", href && "group cursor-pointer hover:bg-surface-2")}>
                  {columns.map((c, i) => (
                    <td key={c.key} className={cn("px-4 py-3 align-middle", c.className)}>
                      {href && i === 0 ? (
                        <Link href={href} className="font-medium text-text group-hover:text-primary after:absolute after:inset-0 relative">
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
      <ul className={cn("divide-y divide-border md:hidden", loading && "opacity-60")}>
        {rows.map((row) => {
          const href = rowHref?.(row);
          const body = (
            <div className="space-y-1.5 px-4 py-3">
              <div className="font-medium text-text">{primary.cell(row)}</div>
              <dl className="grid grid-cols-2 gap-x-3 gap-y-1">
                {columns
                  .filter((c) => c !== primary && !c.hideOnMobile)
                  .map((c) => (
                    <div key={c.key} className="min-w-0">
                      <dt className="text-[11px] text-subtle uppercase">{c.header}</dt>
                      <dd className="truncate text-sm text-text">{c.cell(row)}</dd>
                    </div>
                  ))}
              </dl>
            </div>
          );
          return (
            <li key={rowKey(row)}>
              {href ? (
                <Link href={href} className="block hover:bg-surface-2">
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
