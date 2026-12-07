import { sampleLayer } from './resource-layer';

describe('资源图层', () => {
    it('辐照和风速都读样本，缺省省份不补 0', () => {
        expect(sampleLayer('irradiance')['北京']).toBe(1443.1);
        expect(sampleLayer('wind')['北京']).toBeCloseTo(5.38);
        expect(sampleLayer('wind')['没有的省']).toBeUndefined();
    });
});
