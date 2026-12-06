/**
 * /api/calculate/solar 的电价：读统一电价表，返回「数据截至」；
 * 已取消固定分时的省份必须输入合同电价；查不到的省份不按其他省份兜底。
 */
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

    it('江苏：未核实电价不预填，用户填写的电价才进入测算', async () => {
        const missing = await post({ province: '江苏', selfUseRatio: 70 });
        expect(missing.status).toBe(422);
        expect((await missing.json()).error).toContain('待核实');
        const res = await post({ province: '江苏', selfUseRatio: 70, electricityPrice: 0.85 });
        const json = await res.json();
        expect(res.status).toBe(200);
        expect(json.pricing.sourceStatus).toBe('用户输入');
        const input = calculateSolar.mock.calls[0][0] as any;
        expect(input.electricityPrice).toBe(0.85);
        expect(input.selfUseRatio).toBeCloseTo(0.7, 10);
    });

    it('河北：没有合同电价时 422，提示待核实', async () => {
        const res = await post({ province: '河北' });
        const json = await res.json();
        expect(res.status).toBe(422);
        expect(json.code).toBe('PRICE_UNAVAILABLE');
        expect(json.error).toContain('待核实');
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
