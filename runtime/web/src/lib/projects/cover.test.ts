import { assignProjectCovers, normalizeProjectType, projectCoverSrc } from './cover';

const memory = new Map<string, string>();

beforeAll(() => {
    Object.defineProperty(globalThis, 'window', {
        value: {
            localStorage: {
                getItem: (key: string) => memory.get(key) ?? null,
                setItem: (key: string, value: string) => { memory.set(key, value); },
                clear: () => { memory.clear(); },
            },
        },
        configurable: true,
    });
});

describe('项目专属配图', () => {
    beforeEach(() => {
        memory.clear();
    });

    it('把网页类型归一到移动端同一套类型', () => {
        expect(normalizeProjectType('solar')).toBe('solar_pv');
        expect(normalizeProjectType('pv')).toBe('solar_pv');
        expect(normalizeProjectType('battery')).toBe('storage');
    });

    it('同类型两个项目拿到不同专属图，第三个不再循环复用', () => {
        const projects = [
            { id: 'b', type: 'solar', createdAt: '2026-02-01' },
            { id: 'a', type: 'solar_pv', createdAt: '2026-01-01' },
            { id: 'c', type: 'pv', createdAt: '2026-03-01' },
        ];
        const map = assignProjectCovers(projects);
        expect(map.a).toBe('/images/energy_project_solar_ground.jpg');
        expect(map.b).toBe('/images/energy_project_solar_floating.jpg');
        expect(map.c).toBeUndefined();
        expect(projectCoverSrc(projects[2], map)).toBeNull();
    });

    it('优先使用项目自己的上传图', () => {
        expect(projectCoverSrc({ id: 'p1', type: 'wind', imageUrl: '/uploads/site.jpg' })).toBe('/uploads/site.jpg');
    });
});
