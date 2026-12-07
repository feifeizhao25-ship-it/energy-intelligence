import { capacityText, discountRateText, hoursText, lifetimeWanText, year1Fact, year1WanText } from './result-figures';

describe('结果页缺数', () => {
    it('年发电量缺失时不写成 0 或 NaN', () => {
        expect(year1WanText(undefined)).toBe('无法确认');
        expect(year1WanText(null)).toBe('无法确认');
        expect(year1Fact(undefined, '按假设算出。')).toBe('年发电量无法确认。');
        expect(year1WanText(136900)).toBe('13.7万');
    });

    it('折现率只显示结果里的数', () => {
        expect(discountRateText(undefined)).toBe('未填写');
        expect(discountRateText(0.08)).toBe('8.0%');
        expect(hoursText(undefined)).toBe('未填写');
        expect(lifetimeWanText(undefined)).toBe('无法确认');
        expect(capacityText(undefined, 'kW')).toBe('未填写 kW');
    });
});
