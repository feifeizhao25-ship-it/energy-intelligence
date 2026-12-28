import { assignProjectCovers, classifyProjectSubtype, normalizeProjectType, projectCoverSrc } from './cover';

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
        expect(normalizeProjectType('光伏')).toBe('solar_pv');
    });

    it('按细分类型匹配专属封面，中英文枚举都能识别', () => {
        expect(classifyProjectSubtype({ id: '1', name: '盐城水面光伏', type: 'solar' })).toBe('solar_floating');
        expect(classifyProjectSubtype({ id: '2', type: 'Offshore Wind' })).toBe('wind_offshore');
        expect(classifyProjectSubtype({ id: '3', name: '海岛微电网', type: 'hybrid' })).toBe('hybrid_microgrid');
        const projects = [
            { id: 'a', type: 'solar_pv', name: '地面光伏一期' },
            { id: 'b', type: 'floating', name: '水面光伏' },
        ];
        const map = assignProjectCovers(projects);
        expect(map.a).toBe('/images/energy_project_solar_ground.jpg');
        expect(map.b).toBe('/images/energy_project_solar_floating.jpg');
        expect(projectCoverSrc(projects[1], map)).toBe('/images/energy_project_solar_floating.jpg');
    });

    it('优先使用项目自己的上传图', () => {
        expect(projectCoverSrc({ id: 'p1', type: 'wind', imageUrl: '/uploads/site.jpg' })).toBe('/uploads/site.jpg');
    });
});
