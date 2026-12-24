'use client';

import { SITE_ASSESSMENT_DISCLAIMER } from '@/lib/resource/site-assessment';

type Assessment = {
    disclaimer?: string;
    location?: { lat?: number; lng?: number; province?: string; city?: string; adminSource?: string; name?: string };
    resource?: {
        available?: boolean;
        ghiAnnual?: number;
        ghiUnit?: string;
        meanWind100m?: number;
        windUnit?: string;
        source?: string;
        updatedAt?: string;
        surveyNote?: string;
        message?: string;
        stationNote?: string;
    };
    gridTariff?: {
        status?: string;
        message?: string;
        sourceTitle?: string;
        sourceUrl?: string;
        effectiveDate?: string | null;
    };
    fieldSurvey?: { message?: string };
};

export function SiteAssessmentPanel({ assessment }: { assessment: Assessment | null }) {
    if (!assessment) return null;
    const tariff = assessment.gridTariff || {};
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
                        <p>数据来源：{assessment.resource.source}</p>
                        <p>更新日期：{assessment.resource.updatedAt}</p>
                        <p className="text-xs text-slate-600">{assessment.resource.stationNote}</p>
                        <p className="text-xs text-slate-600">{assessment.resource.surveyNote}</p>
                    </>
                ) : (
                    <p>{assessment.resource?.message || '暂无该点资源样本'}</p>
                )}
            </div>
            <div>
                <h3 className="font-semibold">并网与电价参考</h3>
                <p>状态：{tariff.status}</p>
                <p>{tariff.message}</p>
                <p>文件：{tariff.sourceTitle || '无'}</p>
                {tariff.sourceUrl ? <p className="break-all">官方来源：<a className="underline" href={tariff.sourceUrl} target="_blank" rel="noreferrer">{tariff.sourceUrl}</a></p> : <p>官方来源：无</p>}
                <p>生效日期：{tariff.effectiveDate || '未标注'}</p>
            </div>
            <p className="text-xs text-slate-600">{assessment.fieldSurvey?.message}</p>
        </section>
    );
}
