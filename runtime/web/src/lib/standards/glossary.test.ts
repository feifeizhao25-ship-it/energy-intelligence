import { metricCaption, STANDARDS } from './glossary';

describe('结果页口径', () => {
    it('先写中文名再带缩写，定义来自口径库', () => {
        expect(metricCaption('IRR')).toEqual({
            label: '内部收益率（Internal Rate of Return）',
            plain: STANDARDS.IRR.definition,
        });
        expect(metricCaption('PAYBACK').label).toBe('投资回收期（Payback Period）');
        expect(metricCaption('LCOE').plain).toBe(STANDARDS.LCOE.definition);
        expect(metricCaption('IRR').plain).not.toMatch(/已核验|已审核|\d+%/);
    });
});
