import { getPriceConfig } from './electricity-price';
import { getLatestPrice } from '@/lib/crawler/price-crawler';
import { TariffUnavailableError } from '@/lib/pricing/tariffs';

const NOW = new Date('2026-10-06T00:00:00Z');

describe('getPriceConfig 读统一电价表', () => {
    it('江苏没有已核验到户电价时拒绝作为默认测算依据', async () => {
        expect(() => getPriceConfig('江苏', NOW)).toThrow(TariffUnavailableError);
        await expect(getLatestPrice('江苏')).rejects.toThrow('已核验默认电价');
    });

    it('「江苏省」也能识别省份', () => {
        expect(() => getPriceConfig('江苏省', NOW)).toThrow('江苏');
    });

    it('查不到的省份抛出「暂无该省数据」，不再按通用 0.75 元或北京兜底', () => {
        expect(() => getPriceConfig('西藏', NOW)).toThrow(TariffUnavailableError);
        expect(() => getPriceConfig('西藏', NOW)).toThrow('暂无该省数据');
    });

    it('已取消固定分时的省份（含河北）不出写死时段，提示输入合同电价', () => {
        expect(() => getPriceConfig('河北', NOW)).toThrow('已取消固定分时，按市场化交易价格测算，请输入合同电价');
        expect(() => getPriceConfig('河南', NOW)).toThrow('1656');
    });

    it('getLatestPrice 对已取消固定分时的省份同样拒绝', async () => {
        await expect(getLatestPrice('湖北')).rejects.toThrow('请输入合同电价');
        await expect(getLatestPrice('西藏')).rejects.toThrow('暂无该省数据');
    });
});
