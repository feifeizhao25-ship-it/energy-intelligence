import { findBottomLineViolations } from '@/lib/compliance/bottom-line';
import { slidesFromChapters, workbookFromSheets, type SheetCell } from '@/lib/reports/ooxml-zip';

export const AIGC_EXPORT_LABEL = 'AI 辅助生成，仅供前期测算参考';
export const OFFICE_DISCLAIMER = '本文件只汇总财务测算接口的数字和假设，不构成投资建议，也不承诺回报。';
const MONTHS = ['1月', '2月', '3月', '4月', '5月', '6月', '7月', '8月', '9月', '10月', '11月', '12月'];

export type FinanceExportSnapshot = {
    title: string;
    kind: string;
    assumptions: [string, string | number][];
    monthly: number[];
    cashflows: number[];
    irr: number | null;
    npv: number | null;
    lcoe: number | null;
    payback: number | null;
    sensitivity?: { factor: string; change: string; irr: number | null; payback_years: number | null }[];
    note?: string;
};

function assertClean(text: string) {
    if (findBottomLineViolations(text).length) throw new Error('导出内容未通过合规校验');
}

export function snapshotFromBody(body: Record<string, unknown>, title: string): FinanceExportSnapshot {
    const finance = (body.financeResult && typeof body.financeResult === 'object' ? body.financeResult : {}) as Record<string, unknown>;
    const monthlyRaw = Array.isArray(finance.monthly) ? finance.monthly : Array.isArray(body.monthly) ? body.monthly : [];
    const monthly = monthlyRaw.map((value) => Number(value) || 0);
    while (monthly.length < 12) monthly.push(0);
    const cashflows = (Array.isArray(finance.cashflows) ? finance.cashflows : []).map((value) => Number(value) || 0);
    const assumptionsIn = Array.isArray(finance.assumptions) ? finance.assumptions : [];
    const assumptions: [string, string | number][] = assumptionsIn
        .filter((row) => Array.isArray(row) && row.length >= 2)
        .map((row) => [String(row[0]), typeof row[1] === 'number' ? row[1] : String(row[1] ?? '')]);
    if (!assumptions.length) {
        const project = (body.project && typeof body.project === 'object' ? body.project : {}) as Record<string, unknown>;
        assumptions.push(['项目', String(project.name || title)]);
        if (project.capacity != null) assumptions.push(['装机容量', String(project.capacity)]);
        if (project.electricityPrice != null) assumptions.push(['电价', String(project.electricityPrice)]);
    }
    return {
        title,
        kind: String(finance.kind || (body.project as { projectType?: string } | undefined)?.projectType || '光伏'),
        assumptions,
        monthly: monthly.slice(0, 12),
        cashflows: cashflows.length ? cashflows : [0],
        irr: finance.irr == null ? null : Number(finance.irr),
        npv: finance.npv == null ? null : Number(finance.npv),
        lcoe: finance.lcoe == null ? null : Number(finance.lcoe),
        payback: finance.payback == null && finance.payback_years == null ? null : Number(finance.payback ?? finance.payback_years),
        sensitivity: Array.isArray(finance.sensitivity) ? finance.sensitivity as FinanceExportSnapshot['sensitivity'] : [],
        note: typeof finance.note === 'string' ? finance.note : '逐月发电量与现金流来自本次测算结果。',
    };
}

export function buildOfficeWorkbook(snapshot: FinanceExportSnapshot): Buffer {
    const annual = snapshot.monthly.reduce((sum, value) => sum + value, 0);
    const assumptionRows: SheetCell[][] = [
        ['新能源智库测算工作簿', snapshot.title],
        ['标识', AIGC_EXPORT_LABEL],
        ['说明', OFFICE_DISCLAIMER],
        ['来源', '财务测算接口'],
        ['项目类型', snapshot.kind],
        ['项目', '数值'],
        ...snapshot.assumptions,
        ['内部收益率（%）', snapshot.irr ?? '无唯一解'],
        ['净现值', snapshot.npv ?? '未提供'],
        ['回收期（年）', snapshot.payback ?? '寿命期内未回收'],
        ['度电成本', snapshot.lcoe ?? '未提供'],
    ];
    const monthRows: SheetCell[][] = [
        ['逐月发电量', AIGC_EXPORT_LABEL],
        ['说明', snapshot.note || ''],
        ['月份', '发电量（兆瓦时）'],
        ...snapshot.monthly.map((value, index) => [MONTHS[index], value] as SheetCell[]),
        ['合计', { formula: 'SUM(B4:B15)', value: annual }],
        ['与年发电量核对', { formula: 'B16', value: annual }],
    ];
    const cashRows: SheetCell[][] = [
        ['现金流与回收期', AIGC_EXPORT_LABEL],
        ['说明', '现金流数值与财务测算接口一致；累计现金流用公式逐期相加。'],
        ['年份', '现金流', '累计现金流'],
    ];
    let running = 0;
    snapshot.cashflows.forEach((value, index) => {
        running += value;
        const row = index + 4;
        cashRows.push([
            index,
            value,
            index === 0 ? { formula: 'B4', value: running } : { formula: `C${row - 1}+B${row}`, value: running },
        ]);
    });
    cashRows.push(['回收期（年）', snapshot.payback ?? '寿命期内未回收']);
    cashRows.push(['内部收益率（%）', snapshot.irr ?? '无唯一解']);
    const text = JSON.stringify({ assumptionRows, monthRows, cashRows, snapshot, AIGC_EXPORT_LABEL });
    assertClean(text);
    return workbookFromSheets([
        { name: '核心假设', rows: assumptionRows },
        { name: '逐月发电量', rows: monthRows },
        { name: '现金流与回收期', rows: cashRows },
    ]);
}

export function buildOfficeSlides(snapshot: FinanceExportSnapshot): Buffer {
    const annual = snapshot.monthly.reduce((sum, value) => sum + value, 0);
    const financeLines = [
        `内部收益率：${snapshot.irr ?? '无唯一解'}%`,
        `净现值：${snapshot.npv ?? '未提供'}`,
        `回收期：${snapshot.payback ?? '寿命期内未回收'} 年`,
        `度电成本：${snapshot.lcoe ?? '未提供'}`,
        ...(snapshot.sensitivity || []).map((row) => `${row.factor}${row.change}：内部收益率 ${row.irr ?? '无唯一解'}%，回收期 ${row.payback_years ?? '寿命期内未回收'} 年`),
    ];
    const chapters = [
        { title: '项目概况', lines: [`项目：${snapshot.title}`, `类型：${snapshot.kind}`, AIGC_EXPORT_LABEL, OFFICE_DISCLAIMER, '来源：财务测算接口'] },
        { title: '资源与发电量', lines: [`年发电量 ${annual} 兆瓦时`, snapshot.note || '', snapshot.monthly.map((value, index) => `${MONTHS[index]} ${value}`).join('、')] },
        { title: '财务指标与敏感性', lines: financeLines },
        { title: '风险与待复核项', lines: [AIGC_EXPORT_LABEL, '电价、造价、利用小时数或自用比例变化都会改变测算结果。', '资料若待复核，不得作为结论依据。', OFFICE_DISCLAIMER] },
    ];
    assertClean(JSON.stringify(chapters));
    return slidesFromChapters(chapters);
}
