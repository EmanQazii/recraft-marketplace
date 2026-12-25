"use client";

import { Search, X } from "lucide-react";
import { useEffect, useState } from "react";

import { cn } from "@/lib/cn";
import { Select } from "./field";

/** The row above a list: search, selects and tabs. Wraps on small screens. */
export function FilterBar({ children, className }: { children: React.ReactNode; className?: string }) {
  return <div className={cn("flex flex-col gap-2 border-b border-border p-3 sm:flex-row sm:flex-wrap sm:items-center sm:p-4", className)}>{children}</div>;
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
    <div className="relative w-full sm:w-72">
      <Search className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-subtle" aria-hidden />
      <input
        type="search"
        value={text}
        placeholder={placeholder}
        onChange={(e) => setText(e.target.value)}
        className="h-10 w-full rounded-[var(--radius-field)] border border-border-strong bg-field pr-8 pl-9 text-sm text-text placeholder:text-subtle focus:border-primary focus:outline-none"
        aria-label={placeholder}
      />
      {text ? (
        <button onClick={() => { setText(""); onChange(""); }} className="absolute top-1/2 right-2 -translate-y-1/2 text-subtle hover:text-text" aria-label="Clear search">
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
    <label className="flex items-center gap-2 text-sm text-muted">
      <span className="shrink-0">{label}</span>
      <Select value={value} onChange={(e) => onChange(e.target.value)} className="h-9 sm:w-auto">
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
    <div className="-mx-1 flex gap-1 overflow-x-auto px-1" role="tablist">
      {options.map((o) => (
        <button
          key={o.value}
          role="tab"
          aria-selected={o.value === value}
          onClick={() => onChange(o.value)}
          className={cn(
            "inline-flex h-9 shrink-0 items-center gap-1.5 rounded-full px-3.5 text-sm font-medium transition-colors",
            o.value === value ? "bg-primary text-on-primary" : "text-muted hover:bg-surface-2 hover:text-text",
          )}
        >
          {o.label}
          {o.count ? <span className={cn("rounded-full px-1.5 text-xs", o.value === value ? "bg-white/20" : "bg-surface-2")}>{o.count}</span> : null}
        </button>
      ))}
    </div>
  );
}
