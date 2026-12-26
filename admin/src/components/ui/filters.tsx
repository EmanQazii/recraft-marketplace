"use client";

import { Search, X } from "lucide-react";
import { useEffect, useState } from "react";

import { cn } from "@/lib/cn";
import { Select } from "./field";

/** The row above a list: search, selects and tabs. Wraps on small screens. */
export function FilterBar({ children, className }: { children: React.ReactNode; className?: string }) {
  return <div className={cn("flex flex-col gap-3 px-5 pt-5 pb-4 sm:flex-row sm:flex-wrap sm:items-center sm:px-6", className)}>{children}</div>;
}

/** A search box that reports after the admin stops typing (350 ms). */
export function SearchBox({ value, onChange, placeholder }: { value: string; onChange: (v: string) => void; placeholder: string }) {
  const [text, setText] = useState(value);
  useEffect(() => setText(value), [value]);
  useEffect(() => {
    if (text === value) return;
    const t = setTimeout(() => onChange(text), 350);
    return () => clearTimeout(t);
  }, [text, value, onChange]);
  return (
    <div className="relative w-full sm:ml-auto sm:w-72 sm:order-last">
      <Search className="pointer-events-none absolute top-1/2 left-3.5 size-4 -translate-y-1/2 text-subtle" aria-hidden />
      <input
        type="search"
        value={text}
        placeholder={placeholder}
        onChange={(e) => setText(e.target.value)}
        className="h-10 w-full rounded-full bg-field pr-9 pl-10 text-sm text-text ring-1 ring-transparent ring-inset placeholder:text-subtle/80 hover:ring-border-strong focus:ring-2 focus:ring-primary focus:outline-none [&::-webkit-search-cancel-button]:hidden"
        aria-label={placeholder}
      />
      {text ? (
        <button onClick={() => { setText(""); onChange(""); }} className="absolute top-1/2 right-3 -translate-y-1/2 rounded-full text-subtle hover:text-text" aria-label="Clear search">
          <X className="size-4" />
        </button>
      ) : null}
    </div>
  );
}

export function FilterSelect({
  label,
  value,
  options,
  onChange,
  allLabel = "All",
}: {
  label: string;
  value: string;
  options: { value: string; label: string }[];
  onChange: (v: string) => void;
  allLabel?: string | null;
}) {
  return (
    <label className="flex w-full items-center gap-2.5 text-sm text-muted sm:w-auto">
      <span className="shrink-0">{label}</span>
      <Select value={value} onChange={(e) => onChange(e.target.value)} className="h-10 rounded-full pl-4" wrapperClassName="flex-1 sm:w-auto sm:flex-none">
        {allLabel !== null ? <option value="">{allLabel}</option> : null}
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
      </Select>
    </label>
  );
}

/** Status tabs over a queue ("Pending · Approved · Rejected"), scrollable on phones. */
export function Tabs<V extends string>({
  value,
  options,
  onChange,
}: {
  value: V;
  options: { value: V; label: string; count?: number }[];
  onChange: (v: V) => void;
}) {
  return (
    <div className="flex w-full gap-1 overflow-x-auto rounded-full bg-field p-1 sm:w-auto" role="tablist">
      {options.map((o) => (
        <button
          key={o.value}
          role="tab"
          aria-selected={o.value === value}
          onClick={() => onChange(o.value)}
          className={cn(
            "inline-flex h-8 shrink-0 items-center gap-1.5 rounded-full px-3.5 text-sm font-medium transition-colors",
            o.value === value ? "bg-primary text-on-primary" : "text-muted hover:text-text",
          )}
        >
          {o.label}
          {o.count ? <span className={cn("rounded-full px-1.5 text-xs tabular-nums", o.value === value ? "bg-on-primary/15" : "bg-surface-3")}>{o.count}</span> : null}
        </button>
      ))}
    </div>
  );
}
