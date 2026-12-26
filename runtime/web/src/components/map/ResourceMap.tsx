'use client';

import React, { useEffect, useState } from 'react';
import DomesticTileMap from './DomesticTileMap';
import { resourceLayerCatalog, type ResourceLayerKind } from '@/lib/map/resource-layers';

interface ResourceMapProps {
    layer: string;
    mapStyle: string;
    onSelectLocation: (location: { lat: number; lng: number; name: string }) => void;
    focus?: { lat: number; lng: number };
}

/**
 * 国内地图只有服务端瓦片代理这一条。未配置密钥时不加载高德 JS，也不切到境外地图。
 */
export const MAP_UNAVAILABLE_TEXT = '地图服务暂不可用';
export const MAP_KEY_UNSET_TEXT = '未配置地图密钥';
export const MAP_QUOTA_TEXT = '地图接口额度已达上限';
export const MAP_NOT_FOUND_TEXT = '未找到该地址';

export function mapStatusCopy(reason: string): { title: string; detail: string } {
    if (reason === 'key-unset') {
        return { title: MAP_KEY_UNSET_TEXT, detail: '未配置地图密钥。请直接填写经纬度，或请管理员在服务端配置地图密钥。密钥不会写进页面。' };
    }
    if (reason === 'quota') {
        return { title: MAP_QUOTA_TEXT, detail: '今日地图接口额度已用完，请稍后再试。这不是地址不存在。' };
    }
    if (reason === 'not-found' || reason === 'not_found') {
        return { title: MAP_NOT_FOUND_TEXT, detail: '请换一个更完整的地址，或直接填写经纬度。' };
    }
    return { title: MAP_UNAVAILABLE_TEXT, detail: '地图暂时打不开。可以先填写经纬度继续选址。' };
}

const MapUnavailable = ({ reason, onSelect }: { reason: string; onSelect: (location: { lat: number; lng: number; name: string }) => void }) => {
    const copy = mapStatusCopy(reason);
    const [lat, setLat] = useState('');
    const [lng, setLng] = useState('');
    const latNum = Number(lat);
    const lngNum = Number(lng);
    const valid = lat !== '' && lng !== '' && Number.isFinite(latNum) && Number.isFinite(lngNum)
        && Math.abs(latNum) <= 90 && Math.abs(lngNum) <= 180;
    return (
        <div role="status" className="flex h-full w-full items-center justify-center bg-slate-100 p-6">
            <div className="w-full max-w-sm rounded-2xl border border-slate-200 bg-white p-6 text-center shadow-lg">
                <p className="text-sm font-medium text-slate-500">{MAP_UNAVAILABLE_TEXT}</p>
                <p className="mt-1 text-base font-bold text-slate-800" data-testid="map-status-title">{copy.title}</p>
                <p className="mt-2 text-sm leading-6 text-slate-600">{copy.detail}</p>
                <p className="mt-2 text-xs text-slate-500">默认地图：腾讯地图。高德仅作可切换回退。</p>
                <div className="mt-4 grid grid-cols-2 gap-2 text-left text-xs text-slate-600">
                    <label>纬度<input value={lat} onChange={e => setLat(e.target.value)} inputMode="decimal" placeholder="例如 32.06" className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm" /></label>
                    <label>经度<input value={lng} onChange={e => setLng(e.target.value)} inputMode="decimal" placeholder="例如 118.79" className="mt-1 w-full rounded-lg border border-slate-300 px-2 py-1.5 text-sm" /></label>
                </div>
                <button type="button" disabled={!valid}
                    onClick={() => onSelect({ lat: latNum, lng: lngNum, name: `位置 (${latNum.toFixed(4)}, ${lngNum.toFixed(4)})` })}
                    className="mt-4 w-full rounded-xl bg-blue-600 px-4 py-2 text-sm font-bold text-white disabled:opacity-50">按经纬度查询</button>
            </div>
        </div>
    );
};

export default function ResourceMap({ layer, mapStyle, onSelectLocation, focus, projectMarkers = [] }: ResourceMapProps & { projectMarkers?: Array<{ lat: number; lng: number; name?: string }> }) {
    void mapStyle;
    const [ready, setReady] = useState(false);
    const [domestic, setDomestic] = useState(false);
    const [reason, setReason] = useState('key-unset');
    const catalog = resourceLayerCatalog();
    const resourceLayer: ResourceLayerKind = layer === 'wind' ? 'wind' : layer === 'solar' ? 'solar' : 'none';
    const layerRange = resourceLayer === 'wind'
        ? { min: catalog.windMin ?? 0, max: catalog.windMax ?? 1 }
        : { min: catalog.ghiMin ?? 0, max: catalog.ghiMax ?? 1 };

    useEffect(() => {
        let cancelled = false;
        fetch('/api/map-tiles')
            .then((response) => response.json())
            .then((status) => {
                if (cancelled) return;
                setDomestic(Boolean(status?.enabled));
                setReason(typeof status?.reason === 'string' && status.reason ? status.reason : 'key-unset');
                setReady(true);
            })
            .catch(() => {
                if (cancelled) return;
                setDomestic(false);
                setReady(true);
            });
        return () => { cancelled = true; };
    }, []);

    if (!ready) {
        return <div className="flex h-full w-full items-center justify-center text-sm text-slate-500">正在检查地图配置...</div>;
    }
    if (!domestic) return <MapUnavailable reason={reason} onSelect={onSelectLocation} />;
    return (
        <div className="relative h-full min-h-[400px] w-full flex-1">
            <DomesticTileMap
                focus={focus}
                resourceLayer={resourceLayer}
                layerPoints={catalog.points}
                layerRange={layerRange}
                projectMarkers={projectMarkers}
                controlsClassName="fixed bottom-[calc(5.75rem+env(safe-area-inset-bottom))] right-3 z-40 flex gap-1.5 sm:absolute sm:bottom-auto sm:top-3 sm:z-30"
                onPick={(location) => onSelectLocation({
                    lat: location.lat,
                    lng: location.lng,
                    name: `位置 (${location.lat.toFixed(4)}, ${location.lng.toFixed(4)})`,
                })}
            />
            <p className="pointer-events-none absolute bottom-12 left-3 z-20 max-w-xs rounded bg-white/90 px-3 py-1 text-xs text-slate-700">
                {resourceLayer === 'wind' ? '风速图层' : '辐照图层'}：{catalog.source}。{catalog.surveyNote}。电网接入与用地：暂无合规数据源。
            </p>
        </div>
    );
}
