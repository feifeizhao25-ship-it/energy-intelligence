import { projectMapPoints } from './project-points';

describe('项目分布', () => {
    it('只保留已保存的坐标', () => {
        expect(projectMapPoints([
            { id: 'a', name: '甲', lat: 31.2, lng: 121.5 },
            { id: 'b', name: '乙', lat: 0, lng: 0 },
            { id: 'c', name: '丙' },
            { id: 'd', name: '丁', lat: 0, lng: 0, stations: [{ id: 's1', name: '一号电站', lat: 30.1, lng: 120.2 }] },
        ])).toEqual([
            { id: 'a', label: '甲', lat: 31.2, lng: 121.5 },
            { id: 's1', label: '一号电站', lat: 30.1, lng: 120.2 },
        ]);
    });
});