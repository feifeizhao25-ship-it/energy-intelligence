'use client';

import React, { useEffect, useState } from 'react';
import ResourceMap from './ResourceMap';
import LocationDetail from './LocationDetail';
import {
    Search,
    Map as MapIcon,
    Layers,
    Download,
    BarChart2,
    Activity,
    ArrowRightLeft,
    History,
    Sparkles,
    Trash2
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { MAP_SEARCH_MISS, resolveMapSearch } from '@/lib/map/map-search';
import { SiteAssessmentPanel } from './SiteAssessmentPanel';


/** 图例与工具：收起时是「展开」，展开后改成「收起」，并带上 aria-expanded。 */
export function LegendToolsSummary({ open }: { open: boolean }) {
    const label = open ? '收起' : '展开';
    return (
        <summary
            className="map-side-tools-summary flex cursor-pointer list-none items-center justify-between rounded-2xl border border-white/10 bg-slate-950 px-3 py-2 text-xs font-bold text-white"
            aria-expanded={open}
            aria-label={label}
        >
            图例与工具
            <span className="text-[10px] font-medium text-slate-300">{label}</span>
        </summary>
    );
}

export default function ResourceMapPage() {
    const [selectedLayer, setSelectedLayer] = useState<string>('solar'); // solar, wind, hybrid
    const [legendOpen, setLegendOpen] = useState(false);
    const [selectedLocation, setSelectedLocation] = useState<any>(null);
    const [compareMode, setCompareMode] = useState(false);
    const [compareList, setCompareList] = useState<any[]>([]);
    const [mapStyle, setMapStyle] = useState('dark');
    const [searchQuery, setSearchQuery] = useState('');
    const [searchError, setSearchError] = useState<string | null>(null);
    const [mapCenter, setMapCenter] = useState<{ lat: number; lng: number } | undefined>();
    const [compareAssessments, setCompareAssessments] = useState<any[]>([]);
    const [projectMarkers, setProjectMarkers] = useState<Array<{ lat: number; lng: number; name?: string }>>([]);

    useEffect(() => {
        fetch('/api/projects')
            .then((response) => response.json())
            .then((body) => {
                const rows = Array.isArray(body?.data) ? body.data : [];
                const markers = rows.flatMap((row: any) => {
                    const lat = Number(row.lat ?? row.latitude ?? row.location?.latitude);
                    const lng = Number(row.lng ?? row.longitude ?? row.location?.longitude);
                    if (!Number.isFinite(lat) || !Number.isFinite(lng)) return [];
                    if (Math.abs(lat) < 1e-9 && Math.abs(lng) < 1e-9) return [];
                    return [{ lat, lng, name: String(row.name || '已保存项目') }];
                });
                setProjectMarkers(markers);
            })
            .catch(() => setProjectMarkers([]));
    }, []);

    const handleSearch = async (event?: React.FormEvent) => {
        event?.preventDefault();
        const result = await resolveMapSearch(searchQuery);
        if ('error' in result) {
            setSearchError(result.error || MAP_SEARCH_MISS);
            return;
        }
        setSearchError(null);
        setMapCenter({ lat: result.lat, lng: result.lng });
        setSelectedLocation({ lat: result.lat, lng: result.lng, name: result.name });
    };

    const handleSelectLocation = (loc: any) => {
        if (compareMode) {
            if (compareList.length < 3) {
                setCompareList([...compareList, { ...loc, id: Date.now() }]);
            }
        } else {
            setSelectedLocation(loc);
        }
    };

    return (
        <div className="relative flex h-[calc(100dvh-48px-env(safe-area-inset-bottom))] flex-col overflow-hidden bg-slate-950 text-white">
            {/* Minimal High-Tech Search & Layer Controls */}
            <div className="pointer-events-none absolute inset-x-3 top-2 z-20 flex flex-col gap-2 sm:inset-x-8 sm:top-8 sm:flex-row sm:items-start sm:justify-between sm:gap-3">
                <div className="pointer-events-auto min-w-0 space-y-2 sm:space-y-4">
                    <form onSubmit={handleSearch} className="group flex w-full max-w-full items-center gap-2 rounded-2xl border border-white/10 bg-slate-950 p-1.5 pr-3 shadow-2xl sm:w-80 sm:gap-3 sm:rounded-[32px] sm:p-2 sm:pr-4">
                        <button type="submit" className="rounded-xl bg-emerald-800 p-2.5 sm:rounded-2xl sm:p-3" aria-label="搜索地点">
                            <Search className="h-5 w-5 text-white" />
                        </button>
                        <input
                            type="text"
                            id="map-search-input"
                            value={searchQuery}
                            onChange={(event) => setSearchQuery(event.target.value)}
                            placeholder="搜索地点或经纬度..."
                            className="bg-transparent border-none focus:ring-0 text-sm font-bold text-white placeholder-slate-300 w-full outline-none pointer-events-auto"
                        />
                    </form>
                    {searchError && <p role="alert" className="max-w-xs rounded-2xl bg-slate-950 px-4 py-2 text-sm text-white">{searchError}</p>}

                    <div className="flex gap-2">
                        {['solar', 'wind'].map((l) => (
                            <button
                                key={l}
                                onClick={() => setSelectedLayer(l)}
                                className={cn(
                                    "rounded-2xl px-3 py-2 text-[10px] font-black uppercase tracking-widest transition-all sm:px-6 sm:py-3",
                                    selectedLayer === l
                                        ? "bg-white text-slate-900 shadow-xl"
                                        : "bg-slate-950 border border-white/10 text-slate-200 hover:text-white"
                                )}
                            >
                                {l === 'solar' ? '光伏辐照' : '风电资源'}
                            </button>
                        ))}
                    </div>
                </div>

                <details
                    className="map-side-tools pointer-events-auto w-full min-w-0 text-white sm:w-56"
                    onToggle={(event) => setLegendOpen(event.currentTarget.open)}
                >
                    <LegendToolsSummary open={legendOpen} />
                    <div className="map-side-tools-body mt-2 flex w-full min-w-0 flex-col gap-3 sm:mt-0 sm:items-end sm:gap-4">
                    <div className="flex gap-1 rounded-2xl border border-white/10 bg-slate-950 p-1.5 shadow-2xl">
                        <button
                            onClick={() => setCompareMode(!compareMode)}
                            className={cn(
                                "p-3 rounded-xl transition-all",
                                compareMode ? "bg-emerald-800 text-white shadow-lg" : "text-slate-200 hover:bg-white/5"
                            )}
                            title="多点资源对比"
                        >
                            <ArrowRightLeft className="w-5 h-5" />
                        </button>
                        <button className="p-3 rounded-xl text-slate-200 hover:bg-white/5" title="历史 34 年序列查询">
                            <History className="w-5 h-5" />
                        </button>
                        <button className="p-3 rounded-xl text-slate-200 hover:bg-white/5" title="导出评估报告">
                            <Download className="w-5 h-5" />
                        </button>
                    </div>

                    {/* Legend */}
                    <div className="w-full max-w-full space-y-3 rounded-3xl border border-white/10 bg-slate-950 p-4 shadow-2xl sm:p-5">
                        <div className="flex items-center justify-between gap-2">
                            <h4 className="whitespace-normal break-words text-[10px] font-black uppercase tracking-widest text-slate-200">
                                {selectedLayer === 'solar' ? '辐照分级' : '风速分级'}
                            </h4>
                            <div className="w-1.5 h-1.5 rounded-full bg-green-500"></div>
                        </div>
                        <div className="space-y-2">
                            {[1, 2, 3, 4].map((v) => (
                                <div key={v} className="flex items-center gap-3">
                                    <div className={cn(
                                        "w-8 h-1.5 rounded-full",
                                        v === 1 ? "bg-red-500" : v === 2 ? "bg-orange-500" : v === 3 ? "bg-yellow-400" : "bg-blue-400"
                                    )}></div>
                                    <span className="text-[10px] font-bold text-slate-300">第 {v} 级</span>
                                </div>
                            ))}
                        </div>
                        <p className="text-[10px] leading-4 text-slate-300">图层来自省级离线样本。参考级数据，非现场勘测。电网接入与用地：暂无合规数据源。</p>
                    </div>
                    </div>
                </details>
            </div>

            {/* Compare Sidebar / Drawer */}
            {compareMode && compareList.length > 0 && (
                <div className="absolute bottom-8 left-8 right-8 z-30 pointer-events-none">
                    <div className="max-w-4xl mx-auto flex gap-4 pointer-events-auto animate-in slide-in-from-bottom-8 duration-500">
                        {compareList.map((loc, idx) => (
                            <div key={loc.id} className="flex-1 bg-white p-6 rounded-[32px] shadow-2xl space-y-4 group">
                                <div className="flex justify-between items-start">
                                    <div className="w-8 h-8 rounded-xl bg-slate-100 flex items-center justify-center text-slate-900 font-black text-xs">
                                        {idx + 1}
                                    </div>
                                    <button
                                        onClick={() => setCompareList(compareList.filter(l => l.id !== loc.id))}
                                        className="p-1 text-slate-200 hover:text-red-500 transition-colors"
                                    >
                                        <Trash2 className="w-4 h-4" />
                                    </button>
                                </div>
                                <div className="space-y-1">
                                    <h5 className="font-black text-slate-900 text-sm truncate">{loc.name || '选定位置'}</h5>
                                    <p className="text-[10px] font-bold text-slate-400">{Number(loc.lat).toFixed(3)}，{Number(loc.lng).toFixed(3)}</p>
                                </div>
                                <div className="grid grid-cols-2 gap-2 pt-2 text-[11px] font-bold text-slate-700">
                                    <a className="rounded-2xl bg-slate-50 p-3" href={`/calculator/solar?lat=${loc.lat}&lng=${loc.lng}`}>光伏测算</a>
                                    <a className="rounded-2xl bg-slate-50 p-3" href={`/calculator/wind?lat=${loc.lat}&lng=${loc.lng}`}>风电测算</a>
                                    <a className="rounded-2xl bg-slate-50 p-3" href={`/calculator/storage?lat=${loc.lat}&lng=${loc.lng}`}>储能测算</a>
                                    <span className="rounded-2xl bg-slate-50 p-3">资源待本地点测算</span>
                                </div>
                            </div>
                        ))}
                        {compareList.length > 1 && (
                            <button
                                className="bg-slate-900 text-white px-10 rounded-[32px] font-black text-xs tracking-widest hover:bg-green-600 transition-all flex flex-col items-center justify-center gap-2 group"
                                onClick={async () => {
                                    const response = await fetch('/api/resource/site-assessment', {
                                        method: 'POST',
                                        headers: { 'Content-Type': 'application/json' },
                                        body: JSON.stringify({ points: compareList.map((loc) => ({ lat: loc.lat, lng: loc.lng, name: loc.name })) }),
                                    });
                                    const body = await response.json().catch(() => null);
                                    setCompareAssessments(body?.data?.items || []);
                                }}
                            >
                                <Activity className="w-6 h-6 group-hover:scale-110 transition-transform" />
                                生成多点初评
                            </button>
                        )}
                    </div>
                </div>
            )}

            {/* Instruction Tip */}
            {compareMode && compareList.length === 0 && (
                <div className="absolute inset-0 z-10 flex items-center justify-center pointer-events-none">
                    <div className="bg-slate-900/80 backdrop-blur-xl border border-white/10 px-8 py-5 rounded-full flex items-center gap-4 animate-pulse">
                        <Sparkles className="w-5 h-5 text-green-400" />
                        <span className="text-sm font-black uppercase tracking-widest text-white">请在地图上点击 2-3 个点进行对比评估</span>
                    </div>
                </div>
            )}

            {!compareMode && !selectedLocation && (
                <div className="pointer-events-none fixed inset-x-3 z-30 flex justify-center bottom-[calc(9rem+env(safe-area-inset-bottom))] sm:bottom-[calc(5.75rem+env(safe-area-inset-bottom))] lg:absolute lg:inset-x-0 lg:bottom-8 lg:z-10">
                    <div className="flex max-w-full items-center gap-3 rounded-3xl border border-white/10 bg-slate-900/80 px-4 py-3 shadow-2xl backdrop-blur-xl sm:rounded-full sm:px-6">
                        <MapIcon className="h-4 w-4 shrink-0 text-green-400" />
                        <span className="text-center text-xs font-black uppercase tracking-widest text-white">请在地图上点击任意位置，或在上方搜索地址</span>
                    </div>
                </div>
            )}

            {/* Main Map */}
            <ResourceMap
                layer={selectedLayer}
                mapStyle={mapStyle}
                focus={mapCenter}
                projectMarkers={projectMarkers}
                onSelectLocation={handleSelectLocation}
            />

            {compareAssessments.length > 0 && (
                <div className="absolute inset-x-4 bottom-40 z-40 max-h-[40vh] space-y-3 overflow-y-auto">
                    {compareAssessments.map((item, index) => (
                        <SiteAssessmentPanel key={`${item.location?.lat}-${index}`} assessment={item} />
                    ))}
                </div>
            )}

            {/* Location Detail (L1/L2) */}
            {selectedLocation && !compareMode && (
                <LocationDetail
                    location={selectedLocation}
                    onClose={() => setSelectedLocation(null)}
                />
            )}
        </div>
    );
}
