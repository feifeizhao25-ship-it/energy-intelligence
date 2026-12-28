const STORAGE_KEY = 'energy_project_cover_map_v1';

export const PROJECT_COVER_BY_SUBTYPE: Record<string, string> = {
    solar_ground: '/images/energy_project_solar_ground.jpg',
    solar_floating: '/images/energy_project_solar_floating.jpg',
    wind_offshore: '/images/energy_project_wind_offshore.jpg',
    wind_ridge: '/images/energy_project_wind_ridge.jpg',
    storage_racks: '/images/energy_project_storage_racks.jpg',
    storage_commercial: '/images/energy_project_storage_commercial.jpg',
    hybrid: '/images/energy_project_hybrid.jpg',
    hybrid_microgrid: '/images/energy_project_hybrid_microgrid.jpg',
};

const SUBTYPE_RULES: Array<[string, string[]]> = [
    ['hybrid_microgrid', ['hybrid_microgrid', 'microgrid', '微电网', '微网']],
    ['solar_floating', ['solar_floating', 'floating_pv', 'floating', '水面光伏', '漂浮光伏', '渔光', 'floating solar']],
    ['solar_ground', ['solar_ground', 'ground_mount', '地面光伏', '集中式光伏', '农光']],
    ['wind_offshore', ['wind_offshore', 'offshore_wind', 'offshore', '海上风电', '海上风']],
    ['wind_ridge', ['wind_ridge', 'onshore_wind', 'onshore', '山地风电', '陆上风电']],
    ['storage_commercial', ['storage_commercial', 'commercial_storage', '工商业储能', '用户侧储能']],
    ['storage_racks', ['storage_racks', 'utility_storage', '独立储能', '电站储能']],
    ['hybrid', ['hybrid', '风光互补', '风光储', '混合']],
];

const FAMILY_DEFAULT: Record<string, string> = {
    solar_pv: 'solar_ground',
    wind: 'wind_ridge',
    storage: 'storage_racks',
    hybrid: 'hybrid',
};

export type CoverProject = {
    id: string;
    type?: string | null;
    name?: string | null;
    subtype?: string | null;
    technology?: string | null;
    createdAt?: string | null;
    imageUrl?: string | null;
    coverImage?: string | null;
};

export function normalizeProjectType(type: string | null | undefined): string {
    const value = (type || '').toLowerCase();
    if (['solar', 'solar_pv', 'pv', '光伏', '太阳能'].includes(value) || value.includes('solar') || value.includes('光伏')) return 'solar_pv';
    if (value === 'battery' || value === 'storage' || value.includes('储能')) return 'storage';
    if (value.includes('wind') || value.includes('风电')) return 'wind';
    if (value.includes('microgrid') || value.includes('微电网') || value.includes('hybrid') || value.includes('混合')) return 'hybrid';
    return value;
}

export function classifyProjectSubtype(project: CoverProject): string | null {
    const text = [project.subtype, project.technology, project.type, project.name].filter(Boolean).join(' ').toLowerCase();
    if (!text) return null;
    for (const [subtype, needles] of SUBTYPE_RULES) {
        if (needles.some((needle) => text.includes(needle.toLowerCase()))) return subtype;
    }
    const family = normalizeProjectType(project.type || project.technology || '');
    return FAMILY_DEFAULT[family] ?? null;
}

function readMap(): Record<string, string> {
    if (typeof window === 'undefined') return {};
    try {
        const raw = window.localStorage.getItem(STORAGE_KEY);
        if (!raw) return {};
        const parsed = JSON.parse(raw) as unknown;
        if (!parsed || typeof parsed !== 'object') return {};
        return Object.fromEntries(
            Object.entries(parsed as Record<string, unknown>).filter((entry): entry is [string, string] => typeof entry[1] === 'string'),
        );
    } catch {
        return {};
    }
}

function writeMap(map: Record<string, string>) {
    if (typeof window === 'undefined') return;
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(map));
}

function uploadedCover(project: CoverProject): string | null {
    const candidate = project.imageUrl || project.coverImage;
    if (!candidate || !candidate.trim()) return null;
    if (candidate.startsWith('energy_project_')) return `/images/${candidate}`;
    return candidate;
}

/** 按细分类型匹配专属封面，不再按创建顺序把同类型项目轮流套图。 */
export function assignProjectCovers(projects: CoverProject[]): Record<string, string> {
    const map = readMap();
    for (const project of projects) {
        const subtype = classifyProjectSubtype(project);
        const cover = subtype ? PROJECT_COVER_BY_SUBTYPE[subtype] : null;
        if (cover) map[project.id] = cover;
        else delete map[project.id];
    }
    writeMap(map);
    return map;
}

export function projectCoverSrc(project: CoverProject, map: Record<string, string> = readMap()): string | null {
    const uploaded = uploadedCover(project);
    if (uploaded && !uploaded.includes('energy_project_')) return uploaded;
    if (project.coverImage) {
        return project.coverImage.startsWith('/') ? project.coverImage : `/images/${project.coverImage}`;
    }
    if (map[project.id]) return map[project.id];
    const subtype = classifyProjectSubtype(project);
    return subtype ? PROJECT_COVER_BY_SUBTYPE[subtype] ?? null : null;
}
