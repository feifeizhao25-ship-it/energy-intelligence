'use client';

import { SITE_ASSESSMENT_DISCLAIMER } from '@/lib/resource/site-assessment';

type Assessment = {
    disclaimer?: string;
    location?: { lat?: number; lng?: number; province?: string; city?: string; adminSource?: string; name?: string };
    resource?: {
        available?: boolean;
        ghiAnnual?: number;
        ghiUnit?: string;
        monthlyGhi?: number[];
        meanWind100m?: number;
        windUnit?: string;
        monthlyWind100m?: number[];
        source?: string;
        updatedAt?: string;
        surveyNote?: string;
        message?: string;
        stationNote?: string;
        nearestSample?: { province?: string; city?: string; distanceKm?: number; distance_km?: number };
        nearest_sample?: { province?: string; city?: string; distance_km?: number };
    };
    gridTariff?: {
        status?: string;
        message?: string;
        sourceTitle?: string;
        sourceUrl?: string;
        effectiveDate?: string | null;
        periodSummary?: string;
        period_summary?: string;
        windowsNote?: string;
        peaks?: Array<{ start?: number; end?: number }>;
        flats?: Array<{ start?: number; end?: number }>;
        valleys?: Array<{ start?: number; end?: number }>;
        deepValleys?: Array<{ start?: number; end?: number }>;
        deep_valleys?: Array<{ start?: number; end?: number }>;
    };
    gridConnection?: { message?: string };
    grid_connection?: { message?: string };
    landUse?: { message?: string };
    land_use?: { message?: string };
    fieldSurvey?: { message?: string };
    savedProjects?: Array<{ name?: string; lat?: number; lng?: number }>;
};

function windowsText(windows?: Array<{ start?: number; end?: number }>) {
    return (windows || [])
        .filter((item) => item.start != null && item.end != null)
        .map((item) => `${item.start}:00–${item.end}:00`)
        .join('、');
}

function MonthlyBars({ values, unit }: { values: number[]; unit: string }) {
    const max = Math.max(...values, 1);
    return (
        <div className="mt-2" data-testid="monthly-ghi-chart">
            <p className="text-xs text-slate-600">十二个月辐照（{unit}）</p>
            <div className="mt-1 flex h-16 items-end gap-1">
                {values.map((value, index) => (
                    <div key={index} className="flex flex-1 flex-col items-center gap-1">
                        <div className="w-full rounded-t bg-amber-500" style={{ height: `${Math.max(8, (value / max) * 100)}%` }} title={`${index + 1}月 ${value}`} />
                        <span className="text-[10px] text-slate-500">{index + 1}</span>
                    </div>
                ))}
            </div>
        </div>
    );
}

export function SiteAssessmentPanel({ assessment }: { assessment: Assessment | null }) {
    if (!assessment) return null;
    const tariff = assessment.gridTariff || {};
    const nearest = assessment.resource?.nearestSample || assessment.resource?.nearest_sample;
    const distance = assessment.resource?.nearestSample?.distanceKm ?? assessment.resource?.nearest_sample?.distance_km;
    const monthly = assessment.resource?.monthlyGhi || [];
    const windMonthly = assessment.resource?.monthlyWind100m || [];
    const period = tariff.periodSummary || tariff.period_summary || tariff.windowsNote
        || [windowsText(tariff.peaks) && `峰 ${windowsText(tariff.peaks)}`, windowsText(tariff.flats) && `平 ${windowsText(tariff.flats)}`, windowsText(tariff.valleys) && `谷 ${windowsText(tariff.valleys)}`, windowsText(tariff.deepValleys || tariff.deep_valleys) && `深谷 ${windowsText(tariff.deepValleys || tariff.deep_valleys)}`]
            .filter(Boolean)
            .join('；');
    const gridMessage = assessment.gridConnection?.message || assessment.grid_connection?.message || '暂无合规数据源';
    const landMessage = assessment.landUse?.message || assessment.land_use?.message || '暂无合规数据源';
    return (
        <section className="space-y-3 rounded-xl border border-amber-300 bg-amber-50 p-3 text-sm text-slate-800" data-testid="site-assessment">
            <p className="font-semibold text-amber-900">{assessment.disclaimer || SITE_ASSESSMENT_DISCLAIMER}</p>
            <div>
                <h3 className="font-semibold">选址辅助初评</h3>
                <p>经纬度：{assessment.location?.lat}，{assessment.location?.lng}</p>
                <p>省市：{assessment.location?.province || '未解析'} {assessment.location?.city || ''}</p>
                <p className="text-xs text-slate-600">{assessment.location?.adminSource}</p>
            </div>
            <div>
                <h3 className="font-semibold">资源参考</h3>
                {assessment.resource?.available ? (
                    <>
                        <p>年总水平辐照量：{assessment.resource.ghiAnnual} {assessment.resource.ghiUnit}</p>
                        <p>一百米高度年平均风速：{assessment.resource.meanWind100m} {assessment.resource.windUnit}</p>
                        {nearest ? <p>最近样本站：{nearest.province || ''}{nearest.city || ''}，距离约 {distance} 千米</p> : null}
                        {monthly.length === 12 ? <MonthlyBars values={monthly} unit={assessment.resource.ghiUnit || '千瓦时/平方米'} /> : null}
                        {windMonthly.length === 12 ? <p>月平均风速范围：{Math.min(...windMonthly)}–{Math.max(...windMonthly)} {assessment.resource.windUnit}</p> : null}
                        <p>数据来源：{assessment.resource.source}</p>
                        <p>更新日期：{assessment.resource.updatedAt}</p>
                        <p className="text-xs text-slate-600">{assessment.resource.stationNote}</p>
                        <p className="text-xs text-slate-600">{assessment.resource.surveyNote || '参考级数据，非现场勘测'}</p>
                    </>
                ) : (
                    <p>{assessment.resource?.message || '暂无该点资源样本'}</p>
                )}
            </div>
            <div>
                <h3 className="font-semibold">并网与电价参考</h3>
                <p>电网接入：{gridMessage}</p>
                <p>用地红线：{landMessage}</p>
                <p>状态：{tariff.status}</p>
                <p>{tariff.message}</p>
                {period ? <p>分时时段：{period}</p> : <p>分时时段：待审核/请手动输入</p>}
                <p>文件：{tariff.sourceTitle || '无'}</p>
                {tariff.sourceUrl ? <p className="break-all">官方来源：<a className="underline" href={tariff.sourceUrl} target="_blank" rel="noreferrer">{tariff.sourceUrl}</a></p> : <p>官方来源：无</p>}
                <p>生效日期：{tariff.effectiveDate || '未标注'}</p>
            </div>
            {assessment.savedProjects && assessment.savedProjects.length > 0 ? (
                <div>
                    <h3 className="font-semibold">已保存项目</h3>
                    <ul className="list-disc pl-5">
                        {assessment.savedProjects.map((item) => (
                            <li key={`${item.name}-${item.lat}-${item.lng}`}>{item.name}（{item.lat}，{item.lng}）</li>
                        ))}
                    </ul>
                </div>
            ) : (
                <p className="text-xs text-slate-600">已保存项目：登录后在地图上显示已保存坐标，缺坐标的项目不标点。</p>
            )}
            <p className="text-xs text-slate-600">{assessment.fieldSurvey?.message}</p>
        </section>
    );
}
