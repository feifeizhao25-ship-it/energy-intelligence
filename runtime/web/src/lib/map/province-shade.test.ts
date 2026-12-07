import { provinceGhiShade, sampleProvinceGhi } from './province-shade';

describe('省级色块', () => {
    it('使用离线样本，缺省省份不补 0', () => {
        const values = sampleProvinceGhi();
        expect(values['北京']).toBe(1443.1);
        expect(values['西藏']).toBe(2082.6);
        expect(values['火星']).toBeUndefined();
        const nums = Object.values(values);
        const min = Math.min(...nums);
        const max = Math.max(...nums);
        expect(provinceGhiShade(max, min, max)).not.toBe(provinceGhiShade(min, min, max));
    });
});