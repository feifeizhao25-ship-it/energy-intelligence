jest.mock('@/lib/security/rate-limit', () => ({ enforceRateLimit: async () => null, PUBLIC_RULES: { calculators: {} } }));
const calculateSolar = jest.fn(async (input: unknown) => ({ input }));
jest.mock('@/lib/calculator/solar', () => ({
    ...jest.requireActual('@/lib/calculator/solar'),
    calculateSolar: (input: unknown) => calculateSolar(input),
}));

import { POST } from './route';

const post = (body: Record<string, unknown>) => POST(new Request('http://localhost/api/calculate/solar', {
    method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ lat: 32, lng: 118.8, capacity: 100, ...body }),
}));

describe('/api/calculate/solar 电价', () => {
    beforeEach(() => calculateSolar.mockClear());

    it('江苏：没有已核验默认电价且用户未填时 422，不静默套用旧参考价', async () => {
        const res = await post({ province: '江苏', selfUseRatio: 70 });
        const json = await res.json();
        expect(res.status).toBe(422);
        expect(json.error).toContain('已核验');
        expect(calculateSolar).not.toHaveBeenCalled();
    });

    it('江苏：用户填写电价后按用户输入测算', async () => {
        const res = await post({ province: '江苏', selfUseRatio: 70, electricityPrice: 0.65, feedInTariff: 0.391 });
        const json = await res.json();
        expect(res.status).toBe(200);
        expect(json.pricing.asOfLabel).toBe('电价为用户输入的合同电价');
        expect((calculateSolar.mock.calls[0][0] as any).electricityPrice).toBe(0.65);
    });

    it('河北（已取消固定分时）：没有合同电价时 422，提示输入合同电价', async () => {
        const res = await post({ province: '河北' });
        const json = await res.json();
        expect(res.status).toBe(422);
        expect(json.code).toBe('MARKET_TOU');
        expect(json.error).toContain('已取消固定分时，按市场化交易价格测算，请输入合同电价');
        expect(calculateSolar).not.toHaveBeenCalled();
    });

    it('河北：输入合同电价后按合同电价测算', async () => {
        const res = await post({ province: '河北', contractPrice: 0.52 });
        const json = await res.json();
        expect(res.status).toBe(200);
        expect(json.pricing.asOfLabel).toBe('电价为用户输入的合同电价');
        expect((calculateSolar.mock.calls[0][0] as any).electricityPrice).toBe(0.52);
    });

    it('查不到的省份：422「暂无该省数据」，不按北京兜底', async () => {
        const res = await post({ province: '西藏' });
        const json = await res.json();
        expect(res.status).toBe(422);
        expect(json.error).toContain('暂无该省数据');
        expect(calculateSolar).not.toHaveBeenCalled();
    });
});
