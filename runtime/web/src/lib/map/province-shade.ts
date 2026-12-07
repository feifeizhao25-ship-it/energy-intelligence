import stations from '@/data/domestic-resources.json';

type Station = { province: string; city: string; ghi_annual: number };

/** 每个省保留一条样本。省会同名优先。没有的省不补 0。 */
export function sampleProvinceGhi(): Record<string, number> {
    const picked = new Map<string, number>();
    for (const station of (stations as { stations: Station[] }).stations) {
        if (!picked.has(station.province) || station.city === station.province) {
            picked.set(station.province, station.ghi_annual);
        }
    }
    return Object.fromEntries(picked);
}

/** 用样本自身的最小和最大辐照上色。 */
export function provinceGhiShade(value: number, min: number, max: number): string {
    if (!(max > min)) return 'rgb(226, 232, 240)';
    const t = Math.min(1, Math.max(0, (value - min) / (max - min)));
    const r = Math.round(226 + (245 - 226) * t);
    const g = Math.round(232 + (158 - 232) * t);
    const b = Math.round(240 + (11 - 240) * t);
    return `rgb(${r}, ${g}, ${b})`;
}
