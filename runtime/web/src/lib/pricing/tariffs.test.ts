import {
    TARIFFS, lookupTariff, tariffFreshness, provincesWithPrices, priceAsOfText,
    NO_PROVINCE_DATA,
} from './tariffs';
import { AI_TOOLS } from '@/lib/ai/tools';

jest.mock('@/lib/prisma', () => ({ prisma: {} }));

/** 发改能源规〔2025〕1656 号，2026-03-01 起已取消固定分时的 9 个省份 */
const MARKET_PROVINCES = ['贵州', '河北', '湖北', '陕西', '吉林', '云南', '重庆', '辽宁', '河南'];

describe('统一电价表', () => {
    it('每个条目都有 source / effectiveDate / asOf 字段；未核实的明确写「来源待核实」', () => {
        for (const [key, t] of Object.entries(TARIFFS)) {
            expect(t.province).toBe(key);
            expect(t.source.length).toBeGreaterThan(0);
            expect('effectiveDate' in t).toBe(true);
            expect('asOf' in t).toBe(true);
            if (!t.sourceVerified) expect(t.source).toBe('待核实');
            expect(t.peak).toBeUndefined();
            expect(t.valley).toBeUndefined();
            expect(t.coalBenchmarkPrice).toBeUndefined();
        }
    });

    it.each(MARKET_PROVINCES)('%s：未核实，不预填峰谷价', (province) => {
        const t = TARIFFS[province];
        expect(t.peak).toBeUndefined();
        expect(t.valley).toBeUndefined();
        const found = lookupTariff(province);
        expect(found.status).toBe('unverified');
        if (found.status === 'unverified') expect(found.message).toContain('待核实');
    });

    it('31 个省级行政区都在表里，但都没有预填电价', () => {
        expect(Object.keys(TARIFFS)).toHaveLength(31);
        expect(provincesWithPrices()).toEqual([]);
        const found = lookupTariff('新疆');
        expect(found.status).toBe('unverified');
        if (found.status === 'unverified') expect(found.message).toContain('待核实');
    });

    it('表外名称仍返回「暂无该省数据」', () => {
        const found = lookupTariff('某某');
        expect(found.status).toBe('missing');
        if (found.status === 'missing') expect(found.message).toBe(NO_PROVINCE_DATA);
    });

    it('数据截至：超过 90 天提示「可能已变化」，90 天内不提示；只写年份的按年末算', () => {
        expect(tariffFreshness('2025-12-01', new Date('2026-01-15T00:00:00Z'))).toEqual({ label: '电价数据截至 2025-12', stale: false, staleNote: null });
        expect(tariffFreshness('2025-12-01', new Date('2026-10-06T00:00:00Z')).stale).toBe(true);
        expect(tariffFreshness('2024', new Date('2025-02-01T00:00:00Z'))).toEqual({ label: '电价数据截至 2024 年', stale: false, staleNote: null });
        expect(tariffFreshness(null).label).toBe('电价数据截至：未标注');
        expect(priceAsOfText({ asOfLabel: '电价数据截至 2025-12', staleNote: '可能已变化，请以最新文件为准', source: '来源待核实' }))
            .toBe('电价数据截至 2025-12，可能已变化，请以最新文件为准（来源待核实）');
        // 来源不是「来源待核实」开头时才加「来源：」前缀
        expect(priceAsOfText({ asOfLabel: '电价数据截至 2025-12', source: '某省发改委文件' })).toBe('电价数据截至 2025-12（来源：某省发改委文件）');
    });

    it('AI 工具 get_electricity_price 不预填未核实电价', async () => {
        const js: any = await AI_TOOLS.get_electricity_price.handler({ region: '江苏', type: 'commercial' });
        expect(js.success).toBe(false);
        expect(js.message).toContain('待核实');
        expect(JSON.stringify(js)).not.toContain('0.31');
        const xinjiang: any = await AI_TOOLS.get_electricity_price.handler({ region: '新疆' });
        expect(xinjiang.success).toBe(false);
        expect(xinjiang.message).toContain('待核实');
    });
});
