import { buildSiteAssessment, SITE_ASSESSMENT_DISCLAIMER, UNVERIFIED_TARIFF } from './site-assessment';

describe('选址辅助初评', () => {
    it('给出经纬度、样本来源、更新日期和免责声明，不编造勘测值', () => {
        const result = buildSiteAssessment({ lat: 39.9, lng: 116.41, name: '北京选点' });
        expect(result.disclaimer).toBe(SITE_ASSESSMENT_DISCLAIMER);
        expect(result.location.lat).toBe(39.9);
        expect(result.resource.available).toBe(true);
        if (result.resource.available) {
            expect(result.resource.survey).toBe(false);
            expect(result.resource.source.length).toBeGreaterThan(0);
            expect(result.resource.updatedAt).toBe('2026-11');
        }
        expect(result.fieldSurvey.available).toBe(false);
        expect(result.gridTariff.status).toBe(UNVERIFIED_TARIFF);
    });

    it('江苏展示已核验来源，但不把未给出的到户电价写成默认值', () => {
        const result = buildSiteAssessment({ lat: 32.06, lng: 118.79, province: '江苏', city: '南京' });
        expect(result.gridTariff.sourceUrl).toMatch(/^https?:/);
        expect(result.gridTariff.effectiveDate).toBeTruthy();
        expect(result.gridTariff.usableAsDefault).toBe(false);
        expect(result.gridTariff.message).toContain('手动输入');
    });
});
