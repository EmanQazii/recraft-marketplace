"use client";

import "leaflet/dist/leaflet.css";

import L from "leaflet";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Polyline, TileLayer, Tooltip, useMap } from "react-leaflet";

import type { MapPoint } from "./pin-map";

function Fit({ points }: { points: MapPoint[] }) {
  const map = useMap();
  useEffect(() => {
    const fit = () => {
      map.invalidateSize(); // the container may have been sized after Leaflet measured it (dialogs, drawers)
      if (points.length === 1) map.setView([points[0].lat, points[0].lng], 14);
      else map.fitBounds(L.latLngBounds(points.map((p) => [p.lat, p.lng])), { padding: [32, 32] });
    };
    fit();
    const t = setTimeout(fit, 150);
    return () => clearTimeout(t);
  }, [map, points]);
  return null;
}

export default function PinMapInner({ points, line, interactive, onTilesFailed }: { points: MapPoint[]; line?: boolean; interactive?: boolean; onTilesFailed?: () => void }) {
  const colour = getComputedStyle(document.documentElement).getPropertyValue("--c-primary").trim() || "#626c49";
  const accent = getComputedStyle(document.documentElement).getPropertyValue("--c-accent").trim() || "#a44f2c";
  return (
    <MapContainer center={[points[0].lat, points[0].lng]} zoom={13} scrollWheelZoom={!!interactive} className="h-full w-full">
      <TileLayer attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>' url="https://tile.openstreetmap.org/{z}/{x}/{y}.png"
        eventHandlers={{ tileerror: () => onTilesFailed?.() }}
      />
      {line && points.length > 1 ? <Polyline positions={points.map((p) => [p.lat, p.lng])} pathOptions={{ color: colour, dashArray: "6 6" }} /> : null}
      {points.map((p, i) => (
        <CircleMarker key={i} center={[p.lat, p.lng]} radius={9} pathOptions={{ color: "#fff", weight: 2, fillColor: i === 0 ? colour : accent, fillOpacity: 1 }}>
          {p.label ? <Tooltip permanent direction="top" offset={[0, -8]}>{p.label}</Tooltip> : null}
        </CircleMarker>
      ))}
      <Fit points={points} />
    </MapContainer>
  );
}
