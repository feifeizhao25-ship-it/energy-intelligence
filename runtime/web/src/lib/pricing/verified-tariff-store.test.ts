import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { TARIFFS, lookupTariff, verifiedTariffStoreLoaded, provincesWithPrices, NO_VERIFIED_DEFAULT } from './tariffs';
import { tariffDefaults, resolveStoragePrices, PriceInputError } from './tariff-defaults';

describe('已核验电价库载入', () => {
    it('主逻辑载入 verified-tariffs.json，且不再使用无来源旧固定数值作为默认测算依据', () => {
        expect(verifiedTariffStoreLoaded()).toBe(true);
        const raw = JSON.parse(readFileSync(join(process.cwd(), 'src/data/verified-tariffs.json'), 'utf8'));
        expect(raw.loaded).toBe(true);
        expect(raw.rows.length).toBeGreaterThan(0);
        expect(provincesWithPrices()).toEqual([]);
        const js = lookupTariff('江苏');
        expect(js.status).toBe('unverified');
        if (js.status === 'unverified') {
            expect(js.tariff.sourceUrl).toContain('jiangsu.gov.cn');
            expect(js.tariff.asOf).toBe('2025-06-01');
            expect(js.message).toContain(NO_VERIFIED_DEFAULT);
            expect(js.tariff.peak).toBeUndefined();
        }
    });

    it('待审核省份明确标注，不静默给出默认定价', () => {
        expect(TARIFFS['北京'].verificationStatus).toBe('待审核');
        const defaults = tariffDefaults('北京');
        expect(defaults.status).not.toBe('ok');
        expect(defaults.peak).toBeNull();
        expect(() => resolveStoragePrices('江苏', {})).toThrow(PriceInputError);
        const user = resolveStoragePrices('江苏', { peakPrice: 1.1, valleyPrice: 0.3 });
        expect(user.pricing.sourceStatus).toBe('用户输入');
    });
});
