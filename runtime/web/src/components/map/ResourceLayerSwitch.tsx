'use client';

import { useState } from 'react';
import { sampleLayer } from '@/lib/map/resource-layer';

export function ResourceLayerSwitch() {
    const [kind, setKind] = useState<'irradiance' | 'wind'>('irradiance');
    const values = sampleLayer(kind);
    const names = Object.keys(values).sort();
    return (
        <section data-testid="resource-layers" className="rounded-2xl border border-slate-200 bg-white p-4">
            <h2 className="text-sm font-bold text-slate-900">资源图层</h2>
            <p className="mt-1 text-xs text-slate-500">图层用离线省级样本，不是卫星实况，也不是行政区边界。</p>
            <div className="mt-3 flex gap-2">
                <button type="button" className="rounded-lg border px-3 py-1 text-sm" onClick={() => setKind('irradiance')}>辐照</button>
                <button type="button" className="rounded-lg border px-3 py-1 text-sm" onClick={() => setKind('wind')}>风速</button>
            </div>
            <div className="mt-3 grid grid-cols-4 gap-2 sm:grid-cols-8">
                {names.map((name) => (
                    <div key={name} className="rounded-lg bg-slate-100 px-2 py-2 text-center text-xs">
                        <div>{name}</div>
                        <div className="mt-1 font-bold">{values[name]}</div>
                    </div>
                ))}
            </div>
        </section>
    );
}
