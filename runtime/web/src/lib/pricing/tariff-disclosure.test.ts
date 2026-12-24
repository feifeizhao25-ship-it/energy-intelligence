import { TARIFFS, tariffDisclosure, unverifiedPriceProvinceCount, provincesWithPrices } from './tariffs';

describe('电价来源披露', () => {
    it('每个省份都有来源、核验状态；已核验政策带官方链接', () => {
        for (const t of Object.values(TARIFFS)) {
            const d = tariffDisclosure(t, new Date('2026-10-15'));
            expect(d.source.length).toBeGreaterThan(0);
            expect(d.sourceStatus.length).toBeGreaterThan(0);
            if (t.verificationStatus === 'verified' && t.touStatus === 'fixed') {
                expect(d.sourceUrl).toMatch(/^https?:\/\//);
                expect(d.asOf).not.toBeNull();
            }
            if (t.verificationStatus === '待审核') expect(d.sourceStatus).toBe('待审核');
        }
    });
    it('首页统计如实计数未核验默认电价省份', () => {
        expect(unverifiedPriceProvinceCount()).toBeGreaterThanOrEqual(provincesWithPrices().length);
    });
});
