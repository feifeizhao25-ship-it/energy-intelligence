import { policiesForRegion, policyRegionOptions } from './region-filter';

describe('政策按地区', () => {
    const rows = [
        { title: '全国', region: '全国' },
        { title: '浙江', region: '浙江' },
        { title: '无地区' },
    ];

    it('空筛选返回全部，指定地区只留对得上的', () => {
        expect(policiesForRegion(rows, '').map((row) => row.title)).toEqual(['全国', '浙江', '无地区']);
        expect(policiesForRegion(rows, '浙江').map((row) => row.title)).toEqual(['浙江']);
        expect(policiesForRegion(rows, '火星')).toEqual([]);
        expect(policyRegionOptions(rows)).toEqual(['全国', '浙江']);
    });
});
