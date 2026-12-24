import { lookupTariff, normalizeProvince } from '@/lib/pricing/tariffs';
import { gazetteBuffer } from '@/lib/reports/ooxml-zip';

export const FEASIBILITY_DISCLAIMER = '本初稿仅供参考，不构成投资建议，不含确定性投资结论';

export interface FeasibilityDraftInput {
    name?: string;
    projectType?: string;
    province?: string;
    lat?: string | number;
    lng?: string | number;
    capacity?: string | number;
    electricityPrice?: string | number;
    capex?: string | number;
    metrics?: Record<string, string | number | null | undefined>;
}

export function buildFeasibilityDraft(input: FeasibilityDraftInput) {
    const province = normalizeProvince(input.province);
    const lookup = province ? lookupTariff(province) : { status: 'missing' as const, province: '', message: '待审核/请手动输入' };
    const tariff = lookup.status === 'missing'
        ? { status: '待审核/请手动输入', message: '待审核/请手动输入', sourceTitle: '', sourceUrl: '', effectiveDate: '' }
        : {
            status: lookup.tariff.verificationStatus === 'verified' && lookup.tariff.sourceUrl ? (lookup.status === 'ok' ? '已核验' : '已核验分时政策') : '待审核/请手动输入',
            message: lookup.status === 'ok' ? '已核验到户电价，测算前仍须按合同核对' : (lookup.status === 'unverified' ? '待审核/请手动输入' : lookup.message),
            sourceTitle: lookup.tariff.source,
            sourceUrl: lookup.tariff.sourceUrl || '',
            effectiveDate: lookup.tariff.effectiveDate || '',
        };
    const metricLines: string[][] = [];
    const labels: Record<string, string> = {
        annualGeneration: '首年估算发电量',
        paybackPeriod: '静态回收期',
        irr: '内部收益率',
        npv: '净现值',
        lcoe: '平准化度电成本',
    };
    for (const [key, label] of Object.entries(labels)) {
        const value = input.metrics?.[key];
        if (value !== undefined && value !== null && value !== '') metricLines.push([label, String(value)]);
    }
    const rows = [
        ['免责声明', FEASIBILITY_DISCLAIMER],
        ['项目名称', String(input.name || '未命名项目')],
        ['项目类型', String(input.projectType || '光伏')],
        ['所在省份', province || '未选择'],
        ['纬度', String(input.lat ?? '未填写')],
        ['经度', String(input.lng ?? '未填写')],
        ['装机容量', String(input.capacity ?? '未填写')],
        ['用户确认电价', input.electricityPrice === undefined || input.electricityPrice === '' ? '未填写' : `${input.electricityPrice} 元/千瓦时`],
        ['初始投资', String(input.capex ?? '未填写')],
        ['电价核验状态', tariff.status],
        ['电价说明', tariff.message],
        ['电价文件', tariff.sourceTitle || '无'],
        ['官方来源链接', tariff.sourceUrl || '无'],
        ['生效日期', tariff.effectiveDate || '未标注'],
        ...metricLines,
        ['核心测算假设', '发电量与收益按用户本次填写的参数估算，不是现场实测。'],
        ['核心测算假设', '未核验省份须手动输入电价，本稿不编造到户电价。'],
        ['敏感性说明', '电价、辐照或单位投资变化都会改变测算结果，本稿不给出唯一投资结论。'],
        ['免责声明', FEASIBILITY_DISCLAIMER],
    ];
    return {
        title: `${input.name || '未命名项目'}可行性研究初稿`,
        disclaimer: FEASIBILITY_DISCLAIMER,
        tariff,
        rows,
    };
}

export function feasibilityDocx(input: FeasibilityDraftInput): Buffer {
    const draft = buildFeasibilityDraft(input);
    return gazetteBuffer(draft.title, draft.rows, {
        header: '可行性研究初稿 · 非正式文件',
        footer: FEASIBILITY_DISCLAIMER,
    });
}
