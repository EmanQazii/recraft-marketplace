"use client";

import { ExternalLink, MapPin, Maximize2, WifiOff } from "lucide-react";
import dynamic from "next/dynamic";
import { useState } from "react";

import { cn } from "@/lib/cn";
import { Modal } from "../ui/modal";
import { Skeleton } from "../ui/states";

export type MapPoint = { lat: number; lng: number; label?: string };

const Inner = dynamic(() => import("./pin-map-inner"), { ssr: false, loading: () => <Skeleton className="size-full" /> });

/** Google Maps for one pin, or directions from the first pin to the second. */
export function googleMapsUrl(points: MapPoint[]): string {
  const ll = (p: MapPoint) => `${p.lat},${p.lng}`;
  if (points.length >= 2) return `https://www.google.com/maps/dir/?api=1&origin=${ll(points[0])}&destination=${ll(points[1])}`;
  return `https://www.google.com/maps/search/?api=1&query=${ll(points[0])}`;
}

const tool =
  "inline-flex items-center gap-1.5 rounded-lg border border-border bg-surface/95 px-2.5 py-1.5 text-xs font-medium text-text shadow-card backdrop-blur hover:bg-surface";

/**
 * OpenStreetMap with one or more pins (a profile's workshop, a pickup and drop-off).
 * Expand opens a large map; Google Maps opens the pin (or the route) in a new tab, and is
 * offered on its own if the map tiles cannot load (for example on a network that blocks them).
 */
export function PinMap({ points, line, className }: { points: (MapPoint | null | undefined)[]; line?: boolean; className?: string }) {
  const valid = points.filter((p): p is MapPoint => !!p);
  const [expanded, setExpanded] = useState(false);
  const [tilesFailed, setTilesFailed] = useState(false);

  if (!valid.length) {
    return (
      <div className={cn("grid h-56 place-items-center overflow-hidden rounded-xl border border-border bg-surface-2 text-sm text-muted", className)}>
        <span className="inline-flex items-center gap-1.5"><MapPin className="size-4" /> No location pin</span>
      </div>
    );
  }
  const google = googleMapsUrl(valid);

  return (
    <>
      <div className={cn("relative isolate h-56 overflow-hidden rounded-xl border border-border", className)}>
        <Inner points={valid} line={line} onTilesFailed={() => setTilesFailed(true)} />
        <div className="absolute top-2 right-2 z-[1000] flex gap-1.5">
          <button type="button" className={tool} onClick={() => setExpanded(true)} aria-label="Expand map">
            <Maximize2 className="size-3.5" /> <span className="hidden sm:inline">Expand</span>
          </button>
          <a className={tool} href={google} target="_blank" rel="noopener noreferrer">
            <ExternalLink className="size-3.5" /> Google Maps
          </a>
        </div>
        {tilesFailed ? (
          <div className="absolute inset-x-2 bottom-2 z-[1000] flex items-center gap-2 rounded-lg bg-surface/95 px-3 py-2 text-xs text-muted shadow-card">
            <WifiOff className="size-3.5 shrink-0 text-warning" />
            <span>The map tiles could not load on this network. <a href={google} target="_blank" rel="noopener noreferrer" className="text-primary underline">Open in Google Maps</a></span>
          </div>
        ) : null}
      </div>
      <Modal
        open={expanded}
        onClose={() => setExpanded(false)}
        size="xl"
        title={valid.length > 1 ? "Route" : valid[0].label ?? "Location"}
        description={valid.map((p) => `${p.label ? `${p.label}: ` : ""}${coords(p)}`).join(" · ")}
        footer={
          <a className={tool} href={google} target="_blank" rel="noopener noreferrer">
            <ExternalLink className="size-3.5" /> {valid.length > 1 ? "Directions in Google Maps" : "Open in Google Maps"}
          </a>
        }
      >
        <div className="h-[60vh] overflow-hidden rounded-xl border border-border">
          <Inner points={valid} line={line} interactive onTilesFailed={() => setTilesFailed(true)} />
        </div>
      </Modal>
    </>
  );
}

export function coords(p: { lat: number; lng: number } | null | undefined): string {
  return p ? `${p.lat.toFixed(5)}, ${p.lng.toFixed(5)}` : "—";
}
