import { savedProjectLocation } from './project-location';

describe('项目位置', () => {
    it('没有坐标或 0,0 时不显示位置图', () => {
        expect(savedProjectLocation(null)).toBeNull();
        expect(savedProjectLocation({ lat: 0, lng: 0 })).toBeNull();
        expect(savedProjectLocation({ lat: 30.27, lng: 120.15 })).toEqual({ lat: 30.27, lng: 120.15 });
    });
});
