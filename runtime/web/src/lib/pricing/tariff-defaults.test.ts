/**
 * 风电、储能测算的电价：不再写死（储能峰 1.0 / 谷 0.3 / 平 0.6，风电上网 0.4、自用 0.6），
 * 默认读省级电价表并带出「来源待核实」状态，用户填写的优先；查不到的省份必须由用户填写，不编数字。
 */
jest.mock('@/lib/security/rate-limit', () => ({ enforceRateLimit: async () => null, PUBLIC_RULES: { calculators: {} } }));
const calculateStorage = jest.fn(async (input: any) => ({ input }));
const calculateWind = jest.fn(async (input: any) => ({ input }));
jest.mock('@/lib/calculator/storage', () => ({ calculateStorage: (input: any) => calculateStorage(input) }));
jest.mock('@/lib/calculator/wind', () => ({ calculateWind: (input: any) => calculateWind(input) }));

import { tariffDefaults, resolveStoragePrices, resolveWindPrices, PriceInputError } from './tariff-defaults';
import { TARIFFS, NEW_ENERGY_FEED_IN_BASIS } from './tariffs';
import { POST as storagePost } from '@/app/api/calculate/storage/route';
import { POST as windPost } from '@/app/api/calculate/wind/route';

const NOW = new Date('2026-10-07T00:00:00Z');

describe('电价表：上网电价改称燃煤发电基准价，并说明 136 号文后的市场化', () => {
    it('表里不再有「上网电价」字段，原数值改为 coalBenchmarkPrice（来源待核实）', () => {
        for (const t of Object.values(TARIFFS)) {
            expect('feedInTariff' in t).toBe(false);
            if (t.coalBenchmarkPrice !== undefined) expect(t.sourceVerified).toBe(false);
            // 省份备注只讲分时/用户侧电价；燃煤发电基准价的说明另放，储能页不会看到「上网电价」相关备注
            expect(t.note ?? '').not.toMatch(/脱硫煤|上网电价|燃煤/);
        }
        expect(NEW_ENERGY_FEED_IN_BASIS).toContain('发改价格〔2025〕136 号');
        expect(NEW_ENERGY_FEED_IN_BASIS).toContain('机制电价');
    });

    it('tariffDefaults：未核实的省不预填价格，状态为待核实', () => {
        const d = tariffDefaults('江苏省', NOW);
        expect(d).toMatchObject({ status: 'unverified', province: '江苏', peak: null, valley: null, coalBenchmarkPrice: null, sourceStatus: '待核实' });
        expect(d.message).toContain('待核实');
        expect(tariffDefaults('新疆', NOW).status).toBe('unverified');
    });
});

describe('储能电价', () => {
    it('没填未核实电价时要求用户填写，不预填', () => {
        expect(() => resolveStoragePrices('江苏', {}, { now: NOW })).toThrow(PriceInputError);
        expect(() => resolveStoragePrices('江苏', {}, { now: NOW })).toThrow('待核实');
    });

    it('用户填写的峰谷价可以使用，并记录哪些是用户填的', () => {
        const r = resolveStoragePrices('江苏', { peakPrice: '1.2', valleyPrice: '0.4' }, { now: NOW });
        expect(r.peakPrice).toBe(1.2);
        expect(r.valleyPrice).toBe(0.4);
        expect(r.pricing.userProvided).toEqual(['peakPrice', 'valleyPrice']);
    });

    it('未核实省份：不填就报错，峰谷都填了就按用户输入', () => {
        expect(() => resolveStoragePrices('河北', {}, { now: NOW })).toThrow(PriceInputError);
        expect(() => resolveStoragePrices('新疆', { peakPrice: 1 }, { now: NOW })).toThrow('请填写峰、谷电价');
        const r = resolveStoragePrices('河北', { peakPrice: 0.9, valleyPrice: 0.28 }, { now: NOW });
        expect(r.pricing.sourceStatus).toBe('用户输入');
        expect(r.peakPrice).toBe(0.9);
    });

    it('需要平段价时，未核实的省必须由用户填写，不编造', () => {
        expect(() => resolveStoragePrices('山东', {}, { needsFlat: true, now: NOW })).toThrow('待核实');
        expect(() => resolveStoragePrices('山东', { peakPrice: 1, valleyPrice: 0.3 }, { needsFlat: true, now: NOW })).toThrow('峰、平、谷电价');
    });

    it('填了非法数值直接报错，不静默改成默认值', () => {
        expect(() => resolveStoragePrices('江苏', { peakPrice: 'abc' }, { now: NOW })).toThrow('峰时电价');
        expect(() => resolveStoragePrices('江苏', { valleyPrice: -1 }, { now: NOW })).toThrow('谷时电价');
    });
});

describe('风电电价', () => {
    it('全额上网：没有核实过的上网电价时请用户填写，并附 136 号文说明', () => {
        expect(() => resolveWindPrices('江苏', {}, 'full_export', NOW)).toThrow('136');
        const r = resolveWindPrices('江苏', { feedInTariff: 0.4 }, 'full_export', NOW);
        expect(r.feedInTariff).toBe(0.4);
        expect(r.pricing.feedInBasis).toBe(NEW_ENERGY_FEED_IN_BASIS);
    });

    it('自发自用：用户填写自用电价和上网电价', () => {
        const r = resolveWindPrices('浙江', { electricityPrice: 0.7, feedInTariff: 0.42 }, 'self_use_export', NOW);
        expect(r.feedInTariff).toBe(0.42);
        expect(r.electricityPrice).toBe(0.7);
    });

    it('河北：没有可用的上网电价参考就请用户填写——原因讲 136 号文，不说「已取消固定分时」（分时是用户侧规则）', () => {
        let message = '';
        try { resolveWindPrices('河北', {}, 'full_export', NOW); } catch (e) { message = (e as Error).message; }
        expect(message).toContain('上网电价');
        expect(message).toContain('136');
        expect(message).not.toContain('分时');
        expect(resolveWindPrices('河北', { feedInTariff: 0.3644 }, 'full_export', NOW).feedInTariff).toBe(0.3644);
    });
});

const post = (handler: (req: Request) => Promise<Response>, body: object) => handler(new Request('http://x/api', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ lat: 32, lng: 118.8, capacity: 2000, ...body }),
}));

describe('/api/calculate/storage、/api/calculate/wind 不再写死电价', () => {
    beforeEach(() => { calculateStorage.mockClear(); calculateWind.mockClear(); });

    it('储能：江苏不预填电价，未填写时返回待核实', async () => {
        const res = await post(storagePost, { province: '江苏' });
        expect(res.status).toBe(422);
        expect((await res.json()).error).toContain('待核实');
    });

    it('储能：用户填写的峰谷价可以使用；河北不填返回 422', async () => {
        await post(storagePost, { province: '江苏', peakPrice: 1.3, valleyPrice: 0.2 });
        expect(calculateStorage.mock.calls[0][0].arbitrageConfig).toMatchObject({ peakPrice: 1.3, valleyPrice: 0.2 });
        const res = await post(storagePost, { province: '河北' });
        expect(res.status).toBe(422);
        expect((await res.json()).error).toContain('待核实');
    });

    it('风电：江苏没有核实过的上网电价时请用户填写；填写后可以使用', async () => {
        const res = await post(windPost, { province: '江苏' });
        expect(res.status).toBe(422);
        expect((await res.json()).error).toContain('136');
        const filled = await post(windPost, { province: '江苏', feedInTariff: 0.35 });
        expect(filled.status).toBe(200);
        expect(calculateWind.mock.calls[0][0].businessModel.feedInTariff).toBe(0.35);
    });

    it('风电：河北不填上网电价返回 422，提示讲上网电价原因而不是「已取消固定分时」', async () => {
        const res = await post(windPost, { province: '河北' });
        expect(res.status).toBe(422);
        const { error } = await res.json();
        expect(error).toContain('机制电价');
        expect(error).not.toContain('分时');
    });

    it('风电：未收录省份且没填电价，返回 422，不按 0.4 兜底', async () => {
        const res = await post(windPost, { province: '新疆' });
        expect(res.status).toBe(422);
        expect(calculateWind).not.toHaveBeenCalled();
    });
});

describe('电价输入框说明', () => {
    it('上网电价框：有基准价显示参考值；没有时讲 136 号文；储能分时框才显示分时备注', () => {
        const { describeDefault } = require('@/components/calculator/TariffPriceFields');
        expect(describeDefault(tariffDefaults('江苏', NOW), 'coalBenchmarkPrice')).toContain('136');
        const hebei = describeDefault(tariffDefaults('河北', NOW), 'coalBenchmarkPrice');
        expect(hebei).toContain('机制电价');
        expect(hebei).not.toContain('分时');
        expect(describeDefault(tariffDefaults('河北', NOW), 'peak')).toContain('待核实');
    });
});
