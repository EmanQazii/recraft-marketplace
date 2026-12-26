"use client";

import { ImageOff } from "lucide-react";
import { useState } from "react";

import type { ImageOut } from "@/lib/api/types";
import { cn } from "@/lib/cn";
import { Modal } from "./modal";

/** Backend image URLs may name localhost; they are loaded straight from the backend host. */
export function Thumb({ src, alt, className }: { src?: string | null; alt: string; className?: string }) {
  if (!src) {
    return (
      <div className={cn("grid size-12 shrink-0 place-items-center rounded-lg bg-surface-3 text-subtle", className)}>
        <ImageOff className="size-4" aria-hidden />
      </div>
    );
  }
  // eslint-disable-next-line @next/next/no-img-element
  return <img src={src} alt={alt} loading="lazy" className={cn("size-12 shrink-0 rounded-lg object-cover", className)} />;
}

export function Gallery({ images, alt }: { images: ImageOut[]; alt: string }) {
  const [open, setOpen] = useState<ImageOut | null>(null);
  if (!images.length) return <p className="text-sm text-muted">No photos.</p>;
  const sorted = [...images].sort((a, b) => Number(b.is_primary) - Number(a.is_primary) || a.sort_order - b.sort_order);
  return (
    <>
      <div className="grid grid-cols-3 gap-2 sm:grid-cols-4">
        {sorted.map((img) => (
          <button key={img.id} onClick={() => setOpen(img)} className="group relative aspect-square overflow-hidden rounded-[var(--radius-panel)] bg-surface-2">
            {/* eslint-disable-next-line @next/next/no-img-element */}
            <img src={img.thumb_url} alt={alt} className="size-full object-cover transition-transform group-hover:scale-105" />
            {img.is_primary ? <span className="absolute top-1.5 left-1.5 rounded-full bg-primary px-2 py-0.5 text-[11px] font-semibold text-on-primary">Cover</span> : null}
          </button>
        ))}
      </div>
      <Modal open={!!open} onClose={() => setOpen(null)} title={alt} size="lg">
        {open ? (
          // eslint-disable-next-line @next/next/no-img-element
          <img src={open.url} alt={alt} className="mx-auto max-h-[70vh] rounded-lg" />
        ) : null}
        {open ? <p className="mt-2 text-center text-xs text-muted">{open.width} × {open.height} px · {Math.round(open.size_bytes / 1024)} KB</p> : null}
      </Modal>
    </>
  );
}

export type TimelineItem = { at: string; title: React.ReactNode; body?: React.ReactNode };

export function Timeline({ items }: { items: TimelineItem[] }) {
  if (!items.length) return <p className="text-sm text-muted">No history yet.</p>;
  return (
    <ol className="relative ml-1.5 space-y-5 border-l-2 border-surface-3 pl-5">
      {items.map((it, i) => (
        <li key={i} className="relative">
          <span className="absolute top-1 -left-[27px] size-3 rounded-full bg-primary ring-4 ring-surface" aria-hidden />
          <p className="text-sm font-medium text-text">{it.title}</p>
          {it.body ? <div className="mt-0.5 text-sm text-muted">{it.body}</div> : null}
          <p className="mt-1 text-[13px] text-subtle">{new Date(it.at).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" })}</p>
        </li>
      ))}
    </ol>
  );
}
