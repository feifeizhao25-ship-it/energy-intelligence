'use client';

import { useMemo, useRef, useState } from 'react';

/** Raster basemap. The provider name and tile template come from configuration, not a hardcoded vendor contract. */
export const MAP_PROVIDER = process.env.NEXT_PUBLIC_MAP_PROVIDER || 'openstreetmap';
export const MAP_TILE_TEMPLATE = process.env.NEXT_PUBLIC_MAP_TILE_URL || 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

const TILE = 256;

function world(lat: number, lng: number, zoom: number) {
  const n = 2 ** zoom;
  const x = ((lng + 180) / 360) * n;
  const latRad = (lat * Math.PI) / 180;
  const y = (1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2 * n;
  return { x, y };
}

function unworld(x: number, y: number, zoom: number) {
  const n = 2 ** zoom;
  const lng = (x / n) * 360 - 180;
  const lat = (Math.atan(Math.sinh(Math.PI * (1 - (2 * y) / n))) * 180) / Math.PI;
  return { lat, lng };
}

export function OsmMap({
  onPick,
  markers = [],
}: {
  onPick?: (point: { lat: number; lng: number }) => void;
  markers?: { id: string; label: string; lat: number; lng: number }[];
}) {
  const [center, setCenter] = useState({ lat: 39.8, lng: -98.5 });
  const [zoom, setZoom] = useState(4);
  const drag = useRef<{ x: number; y: number; lat: number; lng: number; moved: boolean } | null>(null);
  const tiles = useMemo(() => {
    const origin = world(center.lat, center.lng, zoom);
    const width = 640;
    const height = 420;
    const out: { key: string; src: string; left: number; top: number }[] = [];
    const minX = Math.floor(origin.x - width / 2 / TILE);
    const maxX = Math.floor(origin.x + width / 2 / TILE);
    const minY = Math.floor(origin.y - height / 2 / TILE);
    const maxY = Math.floor(origin.y + height / 2 / TILE);
    const n = 2 ** zoom;
    for (let y = minY; y <= maxY; y += 1) {
      if (y < 0 || y >= n) continue;
      for (let x = minX; x <= maxX; x += 1) {
        const wrapped = ((x % n) + n) % n;
        out.push({
          key: `${zoom}-${wrapped}-${y}`,
          src: MAP_TILE_TEMPLATE.replace('{z}', String(zoom)).replace('{x}', String(wrapped)).replace('{y}', String(y)),
          left: width / 2 + (x - origin.x) * TILE,
          top: height / 2 + (y - origin.y) * TILE,
        });
      }
    }
    return out;
  }, [center, zoom]);

  function shift(dx: number, dy: number, base = center) {
    const origin = world(base.lat, base.lng, zoom);
    return unworld(origin.x - dx / TILE, origin.y - dy / TILE, zoom);
  }

  return (
    <div className="space-y-2">
      <p className="text-sm text-[var(--text-secondary)]">Basemap provider: {MAP_PROVIDER}. Drag to move, click to drop a point.</p>
      <div
        data-testid="osm-map"
        className="relative h-[420px] overflow-hidden rounded-xl bg-slate-100"
        onPointerDown={(event) => {
          drag.current = { x: event.clientX, y: event.clientY, lat: center.lat, lng: center.lng, moved: false };
          event.currentTarget.setPointerCapture(event.pointerId);
        }}
        onPointerMove={(event) => {
          const origin = drag.current;
          if (!origin) return;
          const dx = event.clientX - origin.x;
          const dy = event.clientY - origin.y;
          if (Math.hypot(dx, dy) < 6) return;
          origin.moved = true;
          setCenter(shift(dx, dy, origin));
        }}
        onClick={(event) => {
          const moved = drag.current?.moved;
          drag.current = null;
          if (moved) return;
          const rect = event.currentTarget.getBoundingClientRect();
          const next = shift(-(event.clientX - rect.left - rect.width / 2), -(event.clientY - rect.top - rect.height / 2));
          setCenter(next);
          onPick?.(next);
        }}
      >
        {tiles.map((tile) => (
          <img key={tile.key} alt="" src={tile.src} className="absolute max-w-none" style={{ left: tile.left, top: tile.top, width: TILE, height: TILE }} />
        ))}
        <span className="pointer-events-none absolute left-1/2 top-1/2 h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-rose-600" />
        {markers.map((item) => {
          const origin = world(center.lat, center.lng, zoom);
          const point = world(item.lat, item.lng, zoom);
          return (
            <span
              key={item.id}
              title={item.label}
              data-testid={`project-point-${item.id}`}
              className="pointer-events-none absolute h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-teal-700"
              style={{ left: 320 + (point.x - origin.x) * TILE, top: 210 + (point.y - origin.y) * TILE }}
            />
          );
        })}
        <div className="absolute right-3 top-3 flex gap-2">
          <button type="button" aria-label="Zoom in" className="rounded bg-white px-2 py-1 text-sm shadow" onClick={() => setZoom((value) => Math.min(12, value + 1))}>+</button>
          <button type="button" aria-label="Zoom out" className="rounded bg-white px-2 py-1 text-sm shadow" onClick={() => setZoom((value) => Math.max(2, value - 1))}>−</button>
        </div>
      </div>
      <p className="text-xs text-[var(--text-tertiary)]">{center.lat.toFixed(4)}, {center.lng.toFixed(4)}</p>
    </div>
  );
}
