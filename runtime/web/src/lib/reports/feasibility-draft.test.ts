import { buildFeasibilityDraft, feasibilityDocx, FEASIBILITY_DISCLAIMER } from './feasibility-draft';

describe('可研初稿', () => {
    it('写入项目参数、电价来源、假设和免责声明，指标用中文', () => {
        const draft = buildFeasibilityDraft({
            name: '苏州屋顶光伏',
            province: '江苏',
            capacity: 100,
            electricityPrice: 0.65,
            metrics: { annualGeneration: 120000, irr: 9.1, lcoe: 0.32 },
        });
        const text = draft.rows.map((row) => row.join(' ')).join('\n');
        expect(draft.disclaimer).toBe(FEASIBILITY_DISCLAIMER);
        expect(text).toContain('苏州屋顶光伏');
        expect(text).toContain('官方来源链接');
        expect(text).toContain('生效日期');
        expect(text).toContain('敏感性说明');
        expect(text).toContain('内部收益率');
        expect(text).toContain('平准化度电成本');
        expect(text).not.toContain('IRR');
        expect(text).not.toContain('LCOE');
        expect(feasibilityDocx({ name: '苏州屋顶光伏', province: '江苏' }).subarray(0, 2).toString()).toBe('PK');
    });
});
