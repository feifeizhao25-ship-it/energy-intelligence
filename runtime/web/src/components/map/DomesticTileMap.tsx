'use client';

import { useEffect, useRef, useState } from 'react';
import { MapApprovalNotice } from './MapApprovalNotice';
import {
    DEFAULT_MAP_CENTER,
    DEFAULT_ZOOM,
    TILE_SIZE,
    latLngToPixel,
    pixelToLatLng,
    tileGrid,
} from '@/lib/map/tile-layout';
import { layerColor, layerValue, type ResourceLayerKind, type ResourceLayerPoint } from '@/lib/map/resource-layers';

export type MapMarker = { lat: number; lng: number; name?: string; kind?: 'pick' | 'project' | 'sample' };

export default function DomesticTileMap({
    onPick,
    initial,
    focus,
    frameSize,
    controlsClassName = 'absolute right-3 top-3 z-20 flex gap-2',
    resourceLayer = 'none',
    layerPoints = [],
    layerRange,
    projectMarkers = [],
}: {
    onPick: (location: { lat: number; lng: number }) => void;
    initial?: { lat: number; lng: number };
    focus?: { lat: number; lng: number };
    frameSize?: { width: number; height: number };
    /** 资源地图在窄屏把缩放条放到右下，避免盖住顶部搜索。位置选择器保持右上。 */
    controlsClassName?: string;
    resourceLayer?: ResourceLayerKind;
    layerPoints?: ResourceLayerPoint[];
    layerRange?: { min: number; max: number };
    projectMarkers?: MapMarker[];
}) {
    const frameRef = useRef<HTMLDivElement>(null);
    const pointerOnMap = useRef(false);
    const dragOrigin = useRef<{ x: number; y: number; lat: number; lng: number; moved: boolean } | null>(null);
    const pinch = useRef<{ distance: number; zoom: number } | null>(null);
    const pointers = useRef(new Map<number, { x: number; y: number }>());
    const [zoom, setZoom] = useState(DEFAULT_ZOOM);
    const [tilesUnavailable, setTilesUnavailable] = useState(false);
    const [view, setView] = useState(focus ?? initial ?? DEFAULT_MAP_CENTER);
    const [marker, setMarker] = useState<{ lat: number; lng: number } | null>(focus ?? initial ?? null);
    const [seenFocus, setSeenFocus] = useState(focus ? `${focus.lat},${focus.lng}` : '');
    const focusKey = focus ? `${focus.lat},${focus.lng}` : '';
    if (focusKey !== seenFocus) {
        setSeenFocus(focusKey);
        if (focus) {
            setView(focus);
            setMarker(focus);
        }
    }
    const [measured, setMeasured] = useState(frameSize ?? { width: 0, height: 0 });
    const size = frameSize ?? measured;

    useEffect(() => {
        if (frameSize) return undefined;
        const el = frameRef.current;
        if (!el || typeof ResizeObserver === 'undefined') return undefined;
        const apply = () => {
            const rect = el.getBoundingClientRect();
            if (rect.width > 0 && rect.height > 0) setMeasured({ width: rect.width, height: rect.height });
        };
        apply();
        const observer = new ResizeObserver(apply);
        observer.observe(el);
        return () => observer.disconnect();
    }, [frameSize]);

    const grid = size.width > 0 && size.height > 0 ? tileGrid(view, zoom, size.width, size.height) : null;
    const markerPx = marker && grid ? latLngToPixel(view, zoom, grid.width, grid.height, marker.lat, marker.lng) : null;
    const gridKey = grid ? `${zoom}:${grid.tiles.map((tile) => `${tile.x},${tile.y}`).join(';')}` : '';
    const [seenGrid, setSeenGrid] = useState(gridKey);
    if (gridKey !== seenGrid) {
        setSeenGrid(gridKey);
        setTilesUnavailable(false);
    }

    const rangeMin = layerRange?.min ?? 0;
    const rangeMax = layerRange?.max ?? 1;

    const pickAt = (clientX: number, clientY: number, target: HTMLDivElement) => {
        if (!grid) return;
        const rect = target.getBoundingClientRect();
        const next = pixelToLatLng(view, zoom, grid.width, grid.height, clientX - rect.left, clientY - rect.top);
        setMarker(next);
        onPick(next);
    };

    return (
        <div ref={frameRef} className="relative h-full min-h-[400px] w-full overflow-hidden bg-slate-100">
            <div
                className="absolute inset-0 touch-none"
                data-testid="map-gesture-surface"
                onPointerDown={(event) => {
                    pointerOnMap.current = true;
                    pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
                    if (pointers.current.size === 2) {
                        const [first, second] = [...pointers.current.values()];
                        pinch.current = { distance: Math.hypot(first.x - second.x, first.y - second.y), zoom };
                        dragOrigin.current = null;
                    } else {
                        dragOrigin.current = { x: event.clientX, y: event.clientY, lat: view.lat, lng: view.lng, moved: false };
                    }
                    event.currentTarget.setPointerCapture(event.pointerId);
                }}
                onPointerMove={(event) => {
                    if (pointers.current.has(event.pointerId)) {
                        pointers.current.set(event.pointerId, { x: event.clientX, y: event.clientY });
                    }
                    if (pointers.current.size >= 2 && pinch.current) {
                        const [first, second] = [...pointers.current.values()];
                        const distance = Math.hypot(first.x - second.x, first.y - second.y);
                        if (pinch.current.distance > 0) {
                            const nextZoom = Math.round(pinch.current.zoom + Math.log2(distance / pinch.current.distance));
                            setZoom(Math.max(3, Math.min(12, nextZoom)));
                        }
                        return;
                    }
                    const origin = dragOrigin.current;
                    if (!origin || !grid) return;
                    const dx = event.clientX - origin.x;
                    const dy = event.clientY - origin.y;
                    if (Math.hypot(dx, dy) < 6) return;
                    origin.moved = true;
                    setView(pixelToLatLng(origin, zoom, grid.width, grid.height, grid.width / 2 - dx, grid.height / 2 - dy));
                }}
                onPointerUp={(event) => {
                    pointers.current.delete(event.pointerId);
                    if (pointers.current.size < 2) pinch.current = null;
                }}
                onPointerCancel={(event) => {
                    pointers.current.delete(event.pointerId);
                    pinch.current = null;
                    dragOrigin.current = null;
                }}
                onClick={(event) => {
                    // 没有落在地图上的 pointerdown（例如搜索按钮松手后的幽灵点击）不改选点。拖动结束也不再当作点选。
                    const dragged = dragOrigin.current?.moved;
                    dragOrigin.current = null;
                    if (!pointerOnMap.current || !grid || dragged) {
                        pointerOnMap.current = false;
                        return;
                    }
                    pointerOnMap.current = false;
                    pickAt(event.clientX, event.clientY, event.currentTarget as HTMLDivElement);
                }}
            >
                {grid?.tiles.map((tile) => (
                    // 瓦片来自自家 /api/map-tiles 代理，按网格逐块绝对定位，并靠 onError 隐藏坏块；
                    // next/image 会改走图片优化接口并默认懒加载，改变加载行为，所以这里保留原生 img。
                    // eslint-disable-next-line @next/next/no-img-element
                    <img
                        key={`${tile.x}-${tile.y}-${tile.left}-${tile.top}`}
                        alt=""
                        width={TILE_SIZE}
                        height={TILE_SIZE}
                        draggable={false}
                        className="map-tile absolute max-w-none"
                        style={{ left: tile.left, top: tile.top, width: TILE_SIZE, height: TILE_SIZE, maxWidth: 'none' }}
                        src={`/api/map-tiles/tile?z=${zoom}&x=${tile.x}&y=${tile.y}`}
                        onError={(event) => {
                            event.currentTarget.hidden = true;
                            setTilesUnavailable(true);
                        }}
                    />
                ))}
                {grid && resourceLayer !== 'none' && layerPoints.map((point) => {
                    const value = layerValue(point, resourceLayer);
                    if (value == null) return null;
                    const px = latLngToPixel(view, zoom, grid.width, grid.height, point.lat, point.lng);
                    return (
                        <span
                            key={`${resourceLayer}-${point.province}-${point.city}`}
                            data-testid="resource-layer-point"
                            title={`${point.province}${point.city} ${value}`}
                            className="pointer-events-none absolute z-[5] h-8 w-8 -translate-x-1/2 -translate-y-1/2 rounded-full border border-white/70"
                            style={{ left: px.x, top: px.y, background: layerColor(value, rangeMin, rangeMax) }}
                        />
                    );
                })}
                {grid && projectMarkers.map((item) => {
                    const px = latLngToPixel(view, zoom, grid.width, grid.height, item.lat, item.lng);
                    return (
                        <span
                            key={`project-${item.name}-${item.lat}-${item.lng}`}
                            data-testid="project-marker"
                            title={item.name || '已保存项目'}
                            className="pointer-events-none absolute z-[6] h-3 w-3 -translate-x-1/2 -translate-y-1/2 rounded-sm border border-white bg-sky-600 shadow"
                            style={{ left: px.x, top: px.y }}
                        />
                    );
                })}
                {markerPx && (
                    <span
                        data-testid="map-marker"
                        role="img"
                        aria-label="已选位置"
                        className="pointer-events-none absolute z-10 h-4 w-4 -translate-x-1/2 -translate-y-1/2 rounded-full border-2 border-white bg-rose-600 shadow"
                        style={{ left: markerPx.x, top: markerPx.y }}
                    />
                )}
            </div>
            {tilesUnavailable && (
                <p role="status" data-testid="map-tiles-unavailable" className="pointer-events-none absolute inset-x-3 top-1/2 z-20 -translate-y-1/2 rounded-xl bg-white/95 px-4 py-3 text-center text-sm font-medium text-slate-900 shadow">
                    地图瓦片暂时不可用
                </p>
            )}
            <div data-testid="map-zoom-controls" className={controlsClassName}>
                <button type="button" aria-label="放大" className="rounded bg-white px-2 py-1 text-sm font-medium text-slate-900 shadow" onClick={() => setZoom((value) => Math.min(12, value + 1))}>放大</button>
                <button type="button" aria-label="缩小" className="rounded bg-white px-2 py-1 text-sm font-medium text-slate-900 shadow" onClick={() => setZoom((value) => Math.max(3, value - 1))}>缩小</button>
                <button type="button" aria-label="回到全国" className="rounded bg-white px-2 py-1 text-sm font-medium text-slate-900 shadow" onClick={() => setView(DEFAULT_MAP_CENTER)}>回到全国</button>
            </div>
            <p className="absolute bottom-3 left-3 rounded bg-white/90 px-3 py-1 text-xs text-slate-600">拖动平移，点击选点。瓦片密钥留在服务端。</p>
            <MapApprovalNotice />
        </div>
    );
}
