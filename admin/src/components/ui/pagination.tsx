"use client";

import { ChevronLeft, ChevronRight } from "lucide-react";

import { Button } from "./button";

export function Pagination({
  total,
  limit,
  offset,
  onChange,
}: {
  total: number;
  limit: number;
  offset: number;
  onChange: (offset: number) => void;
}) {
  if (total <= limit && offset === 0) {
    return <p className="px-5 py-3.5 text-[13px] text-subtle sm:px-6">{total === 1 ? "1 result" : `${total} results`}</p>;
  }
  const from = total === 0 ? 0 : offset + 1;
  const to = Math.min(offset + limit, total);
  return (
    <div className="flex items-center justify-between gap-3 border-t border-border px-5 py-3 sm:px-6">
      <p className="text-[13px] text-subtle tabular-nums">
        {from}–{to} of {total}
      </p>
      <div className="flex gap-2">
        <Button size="sm" onClick={() => onChange(Math.max(0, offset - limit))} disabled={offset === 0} aria-label="Previous page" icon={<ChevronLeft className="size-4" />}>
          <span className="hidden sm:inline">Previous</span>
        </Button>
        <Button size="sm" onClick={() => onChange(offset + limit)} disabled={to >= total} aria-label="Next page">
          <span className="hidden sm:inline">Next</span>
          <ChevronRight className="size-4" />
        </Button>
      </div>
    </div>
  );
}
