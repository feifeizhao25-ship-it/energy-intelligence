// 测算用电价配置：只读 lib/pricing/tariffs.ts 一张表
import { getPriceConfig } from './electricity-price';
import { getLatestPrice } from '@/lib/crawler/price-crawler';
import { TARIFFS, TariffUnavailableError } from '@/lib/pricing/tariffs';

const NOW = new Date('2026-10-06T00:00:00Z');

describe('getPriceConfig 读统一电价表', () => {
    it('未核实的省不预填峰谷价，要求用户填写', async () => {
        expect(TARIFFS['江苏'].valley).toBeUndefined();
        expect(() => getPriceConfig('江苏', NOW)).toThrow(TariffUnavailableError);
        expect(() => getPriceConfig('江苏', NOW)).toThrow('待核实');
        await expect(getLatestPrice('江苏')).rejects.toThrow('待核实');
    });

    it('「江苏省」同样不预填', () => {
        expect(() => getPriceConfig('江苏省', NOW)).toThrow('江苏电价待核实');
    });

    it('31 省都在表里，表外名称才说暂无该省数据', () => {
        expect(() => getPriceConfig('西藏', NOW)).toThrow('待核实');
        expect(() => getPriceConfig('某某特别区', NOW)).toThrow('暂无该省数据');
    });

    it('河北、河南也不再预填电价', () => {
        expect(() => getPriceConfig('河北', NOW)).toThrow('待核实');
        expect(() => getPriceConfig('河南', NOW)).toThrow('待核实');
    });
});
