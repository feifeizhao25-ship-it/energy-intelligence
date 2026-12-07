import { resourceFromBackend, shownResource } from './backend-resource';

describe('后端资源字段', () => {
    it('认真机复测的下划线字段，缺测不显示成 0 或 A', () => {
        const solar = resourceFromBackend({ lat: 30.27, lng: 120.15, ghi: 1290.7, score: 33.8, gb_grade: 'C' });
        expect(solar.ghi).toBe(1290.7);
        expect(solar.score).toBe(33.8);
        expect(solar.grade).toBe('C');
        expect(shownResource(solar.dni)).toBe('—');

        const wind = resourceFromBackend({ lat: 41, lng: 113, mean_speed: 6.04, score: 31.9, gb_grade: 2 });
        expect(wind.meanSpeed).toBe(6.04);
        expect(wind.grade).toBe('2');
        expect(shownResource(wind.ghi)).toBe('—');
        expect(resourceFromBackend({}).grade).toBeNull();
    });
});
