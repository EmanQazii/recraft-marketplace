"use client";

import { MapPin } from "lucide-react";
import dynamic from "next/dynamic";

import { cn } from "@/lib/cn";
import { Skeleton } from "../ui/states";

export type MapPoint = { lat: number; lng: number; label?: string };

const Inner = dynamic(() => import("./pin-map-inner"), { ssr: false, loading: () => <Skeleton className="size-full" /> });

/** OpenStreetMap with one or more pins (a profile's workshop, a pickup and drop-off). */
export function PinMap({ points, line, className }: { points: (MapPoint | null | undefined)[]; line?: boolean; className?: string }) {
  const valid = points.filter((p): p is MapPoint => !!p);
  return (
    <div className={cn("h-56 overflow-hidden rounded-xl border border-border", className)}>
      {valid.length ? (
        <Inner points={valid} line={line} />
      ) : (
        <div className="grid size-full place-items-center bg-surface-2 text-sm text-muted">
          <span className="inline-flex items-center gap-1.5"><MapPin className="size-4" /> No location pin</span>
        </div>
      )}
    </div>
  );
}

export function coords(p: { lat: number; lng: number } | null | undefined): string {
  return p ? `${p.lat.toFixed(5)}, ${p.lng.toFixed(5)}` : "—";
}
