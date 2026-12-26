import seed from '@/data/domestic-resources.json';

export const RESOURCE_LAYER_SURVEY_NOTE = '参考级数据，非现场勘测';
export const NO_COMPLIANT_SOURCE = '暂无合规数据源';

export type ResourceLayerKind = 'solar' | 'wind' | 'none';

export interface ResourceLayerPoint {
    province: string;
    city: string;
    lat: number;
    lng: number;
    ghiAnnual: number;
    meanWind100m: number;
    monthlyGhi: number[];
    monthlyWind100m: number[];
}

export function resourceLayerCatalog() {
    const stations = Array.isArray(seed.stations) ? seed.stations : [];
    const points: ResourceLayerPoint[] = [];
    for (const row of stations) {
        const monthlyGhi = Array.isArray(row.monthly_ghi) ? row.monthly_ghi.map(Number) : [];
        const monthlyWind = Array.isArray(row.monthly_wind_100m) ? row.monthly_wind_100m.map(Number) : [];
        if (monthlyGhi.length !== 12) continue;
        points.push({
            province: String(row.province || ''),
            city: String(row.city || ''),
            lat: Number(row.lat),
            lng: Number(row.lng),
            ghiAnnual: Number(row.ghi_annual || monthlyGhi.reduce((sum, value) => sum + value, 0)),
            meanWind100m: Number(row.mean_wind_100m || 0),
            monthlyGhi,
            monthlyWind100m: monthlyWind.length === 12 ? monthlyWind : [],
        });
    }
    const ghi = points.map((point) => point.ghiAnnual);
    const wind = points.map((point) => point.meanWind100m);
    return {
        kind: '省级离线样本图层',
        survey: false,
        surveyNote: RESOURCE_LAYER_SURVEY_NOTE,
        source: '离线样本：NASA POWER 气候态月均值（省会坐标点）',
        licenseNote: String(seed.license_note || ''),
        updatedAt: '2026-11',
        ghiUnit: '千瓦时/平方米·年',
        windUnit: '米/秒',
        ghiMin: ghi.length ? Math.min(...ghi) : null,
        ghiMax: ghi.length ? Math.max(...ghi) : null,
        windMin: wind.length ? Math.min(...wind) : null,
        windMax: wind.length ? Math.max(...wind) : null,
        points,
        gridConnection: { available: false, message: NO_COMPLIANT_SOURCE },
        landUse: { available: false, message: NO_COMPLIANT_SOURCE },
    };
}

export function layerValue(point: ResourceLayerPoint, layer: ResourceLayerKind): number | null {
    if (layer === 'solar') return point.ghiAnnual;
    if (layer === 'wind') return point.meanWind100m;
    return null;
}

export function layerColor(value: number, min: number, max: number): string {
    if (!Number.isFinite(value) || max <= min) return 'rgba(14, 165, 233, 0.55)';
    const t = Math.max(0, Math.min(1, (value - min) / (max - min)));
    const hue = 210 - t * 180;
    return `hsla(${hue}, 85%, 48%, 0.62)`;
}

export function haversineKm(lat1: number, lng1: number, lat2: number, lng2: number): number {
    const radius = 6371;
    const phi1 = lat1 * Math.PI / 180;
    const phi2 = lat2 * Math.PI / 180;
    const dPhi = (lat2 - lat1) * Math.PI / 180;
    const dLambda = (lng2 - lng1) * Math.PI / 180;
    const a = Math.sin(dPhi / 2) ** 2 + Math.cos(phi1) * Math.cos(phi2) * Math.sin(dLambda / 2) ** 2;
    return 2 * radius * Math.asin(Math.min(1, Math.sqrt(a)));
}

export function nearestLayerPoint(lat: number, lng: number, points = resourceLayerCatalog().points) {
    let best: ResourceLayerPoint | null = null;
    let bestKm = Number.POSITIVE_INFINITY;
    for (const point of points) {
        const km = haversineKm(lat, lng, point.lat, point.lng);
        if (km < bestKm) {
            best = point;
            bestKm = km;
        }
    }
    return best ? { ...best, distanceKm: Number(bestKm.toFixed(1)) } : null;
}
