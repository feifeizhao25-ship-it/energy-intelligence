'use client';

import { useEffect, useState } from 'react';

/** 地图审图号。从服务端 MAP_APPROVAL_NO 读取，未配置时明确写出，不编造编号。 */
export function MapApprovalNotice() {
    const [label, setLabel] = useState('审图号未配置');
    useEffect(() => {
        let cancelled = false;
        fetch('/api/map-tiles')
            .then((response) => response.json())
            .then((body) => {
                if (cancelled) return;
                const next = typeof body?.approvalLabel === 'string' && body.approvalLabel.trim()
                    ? body.approvalLabel.trim()
                    : '审图号未配置';
                setLabel(next);
            })
            .catch(() => {
                if (!cancelled) setLabel('审图号未配置');
            });
        return () => { cancelled = true; };
    }, []);
    return (
        <p data-testid="map-approval" className="pointer-events-none absolute bottom-3 right-3 z-10 rounded bg-white/95 px-2 py-1 text-xs font-bold text-slate-800">
            {label}
        </p>
    );
}
