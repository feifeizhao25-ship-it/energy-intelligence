import stations from '@/data/domestic-resources.json';

type Station = { province: string; city: string; ghi_annual: number; monthly_wind_100m?: number[] };

function prefer(current: Map<string, number>, station: Station, value: number) {
    if (!current.has(station.province) || station.city === station.province) current.set(station.province, value);
}

/** 辐照用年总量，风速用 100 米月样本的平均。没有完整样本的省不出现。 */
export function sampleLayer(kind: 'irradiance' | 'wind'): Record<string, number> {
    const picked = new Map<string, number>();
    for (const station of (stations as { stations: Station[] }).stations) {
        if (kind === 'irradiance') {
            prefer(picked, station, station.ghi_annual);
            continue;
        }
        const speeds = station.monthly_wind_100m ?? [];
        if (speeds.length !== 12 || speeds.some((item) => !Number.isFinite(item))) continue;
        const mean = Math.round((speeds.reduce((sum, item) => sum + item, 0) / 12) * 100) / 100;
        prefer(picked, station, mean);
    }
    return Object.fromEntries(picked);
}
