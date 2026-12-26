import { buildOfficeSlides, buildOfficeWorkbook, snapshotFromBody, AIGC_EXPORT_LABEL } from './office-finance';

function inflate(buffer: Buffer): string {
    return buffer.toString('utf8');
}

describe('测算 Excel/PPT 导出', () => {
    const snapshot = snapshotFromBody({
        financeResult: {
            kind: '光伏',
            irr: 8.25,
            npv: 1200,
            lcoe: 0.31,
            payback: 9.5,
            monthly: [10, 11, 12, 13, 14, 15, 16, 15, 14, 13, 12, 11],
            cashflows: [-100, 20, 20, 20],
            assumptions: [['电价', 0.4], ['容量因子', 0.18]],
        },
    }, '苏州光伏');

    it('Excel 含三张表、公式、测算数字和生成标识', () => {
        const text = inflate(buildOfficeWorkbook(snapshot));
        expect(text).toContain('核心假设');
        expect(text).toContain('逐月发电量');
        expect(text).toContain('现金流与回收期');
        expect(text).toContain('SUM(B4:B15)');
        expect(text).toContain('8.25');
        expect(text).toContain(AIGC_EXPORT_LABEL);
        expect(text).toContain('仅供前期测算参考');
    });

    it('PPT 含固定章节和生成标识', () => {
        const text = inflate(buildOfficeSlides(snapshot));
        expect(text).toContain('项目概况');
        expect(text).toContain('资源与发电量');
        expect(text).toContain('财务指标与敏感性');
        expect(text).toContain('风险与待复核项');
        expect(text).toContain(AIGC_EXPORT_LABEL);
    });
});
