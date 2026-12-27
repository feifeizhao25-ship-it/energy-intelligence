const STORAGE_KEY = 'energy_project_cover_map_v1';

export const PROJECT_COVER_IMAGES: Record<string, readonly [string, string]> = {
    solar_pv: ['/images/energy_project_solar_ground.jpg', '/images/energy_project_solar_floating.jpg'],
    wind: ['/images/energy_project_wind_offshore.jpg', '/images/energy_project_wind_ridge.jpg'],
    storage: ['/images/energy_project_storage_racks.jpg', '/images/energy_project_storage_commercial.jpg'],
    hybrid: ['/images/energy_project_hybrid.jpg', '/images/energy_project_hybrid_microgrid.jpg'],
};

export type CoverProject = {
    id: string;
    type?: string | null;
    createdAt?: string | null;
    imageUrl?: string | null;
    coverImage?: string | null;
};

export function normalizeProjectType(type: string | null | undefined): string {
    const value = (type || '').toLowerCase();
    if (value === 'solar' || value === 'solar_pv' || value === 'pv') return 'solar_pv';
    if (value === 'battery' || value === 'storage') return 'storage';
    return value;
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
    return candidate && candidate.trim() ? candidate : null;
}

/** 按创建时间和稳定项目 ID 分配不重复专属图，并写入 localStorage。 */
export function assignProjectCovers(projects: CoverProject[]): Record<string, string> {
    const map = readMap();
    const byType = new Map<string, CoverProject[]>();
    for (const project of projects) {
        const type = normalizeProjectType(project.type);
        if (!PROJECT_COVER_IMAGES[type]) continue;
        const list = byType.get(type) ?? [];
        list.push(project);
        byType.set(type, list);
    }
    for (const [type, list] of byType) {
        const images = PROJECT_COVER_IMAGES[type];
        const sorted = [...list].sort((a, b) => {
            const time = String(a.createdAt || '').localeCompare(String(b.createdAt || ''));
            return time !== 0 ? time : a.id.localeCompare(b.id);
        });
        const used = new Set<string>();
        for (const project of sorted) {
            const existing = map[project.id];
            if (existing && images.includes(existing)) used.add(existing);
        }
        for (const project of sorted) {
            const existing = map[project.id];
            if (existing && images.includes(existing)) continue;
            const next = images.find((image) => !used.has(image));
            if (!next) {
                delete map[project.id];
            } else {
                map[project.id] = next;
                used.add(next);
            }
        }
    }
    writeMap(map);
    return map;
}

export function projectCoverSrc(project: CoverProject, map: Record<string, string> = readMap()): string | null {
    const uploaded = uploadedCover(project);
    if (uploaded) return uploaded;
    if (map[project.id]) return map[project.id];
    if (Object.keys(map).length > 0) return null;
    const images = PROJECT_COVER_IMAGES[normalizeProjectType(project.type)];
    return images ? images[0] : null;
}
