'use client';

import { useState } from 'react';
import { GAZETTE_APPROVAL } from '@/lib/reports/report-builders';

export function OfficeExportButtons({ title, rows, project, financeResult }: { title: string; rows: string[][]; project?: Record<string, unknown>; financeResult?: Record<string, unknown> }) {
    const [message, setMessage] = useState('');
    async function download(format: 'xlsx' | 'pptx' | 'docx' | 'pdf', template: 'office' | 'feasibility' = 'office') {
        setMessage('');
        const response = await fetch('/api/exports/office', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ format, title, rows, template, project, financeResult }),
        });
        if (!response.ok) {
            const payload = await response.json().catch(() => null);
            setMessage(payload?.message || '导出没有完成');
            return;
        }
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        const ext = format === 'xlsx' ? 'xlsx' : format === 'docx' ? 'docx' : format === 'pdf' ? 'pdf' : 'pptx';
        link.download = template === 'feasibility' ? `可研初稿.${ext}` : format === 'docx' ? `新能源智库-公文草稿.${ext}` : `新能源智库.${ext}`;
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 1000);
    }
    return <div className="flex flex-wrap items-center gap-2">
        <button type="button" className="rounded-xl border border-slate-300 px-3 py-2 text-sm" onClick={() => download('xlsx')}>导出 Excel</button>
        <button type="button" className="rounded-xl border border-slate-300 px-3 py-2 text-sm" onClick={() => download('pptx')}>导出 PPT</button>
        <button type="button" className="rounded-xl border border-slate-300 px-3 py-2 text-sm" onClick={() => download('docx')}>导出公文草稿</button>
        <button type="button" className="rounded-xl border border-slate-300 px-3 py-2 text-sm" onClick={() => download('docx', 'feasibility')}>导出可研初稿 Word</button>
        <button type="button" className="rounded-xl border border-slate-300 px-3 py-2 text-sm" onClick={() => download('pdf', 'feasibility')}>导出可研初稿 PDF</button>
        <p className="basis-full text-xs leading-5 text-slate-500">资料汇编草稿，非正式公文。{GAZETTE_APPROVAL.note}</p>
        <p className="basis-full text-xs leading-5 text-amber-800">本初稿仅供参考，不构成投资建议，不含确定性投资结论</p>
        {message && <p className="text-sm text-amber-800">{message}</p>}
    </div>;
}
