import { resolveDomesticStation } from '@/lib/api/domestic-station';
import { nearestLayerPoint } from '@/lib/map/resource-layers';
import { lookupTariff, normalizeProvince } from '@/lib/pricing/tariffs';

export const SITE_ASSESSMENT_DISCLAIMER = '初评结果仅供参考，不构成投资建议或现场勘测结论';
export const UNVERIFIED_TARIFF = '待审核/请手动输入';
export const RESOURCE_UPDATED = '2026-11';

export interface SiteAssessmentInput {
    lat: number;
    lng: number;
    name?: string;
    province?: string;
    city?: string;
}

function tariffBlock(province: string) {
    const lookup = lookupTariff(province);
    if (lookup.status === 'missing') {
        return {
            province,
            status: UNVERIFIED_TARIFF,
            usableAsDefault: false,
            message: UNVERIFIED_TARIFF,
            sourceTitle: '',
            sourceUrl: '',
            effectiveDate: null as string | null,
        };
    }
    const tariff = lookup.tariff;
    const verified = tariff.verificationStatus === 'verified' && Boolean(tariff.sourceUrl);
    const periodSummary = verified
        ? (tariff.windowsNote
            || [
                tariff.peaks?.length ? `峰 ${tariff.peaks.map((item) => `${item.start}:00–${item.end}:00`).join('、')}` : '',
                tariff.flats?.length ? `平 ${tariff.flats.map((item) => `${item.start}:00–${item.end}:00`).join('、')}` : '',
                tariff.valleys?.length ? `谷 ${tariff.valleys.map((item) => `${item.start}:00–${item.end}:00`).join('、')}` : '',
                tariff.deepValleys?.length ? `深谷 ${tariff.deepValleys.map((item) => `${item.start}:00–${item.end}:00`).join('、')}` : '',
            ].filter(Boolean).join('；'))
        : '';
    if (!verified || lookup.status === 'unverified') {
        return {
            province: lookup.province,
            status: UNVERIFIED_TARIFF,
            usableAsDefault: false,
            message: UNVERIFIED_TARIFF,
            sourceTitle: tariff.source,
            sourceUrl: tariff.sourceUrl || '',
            effectiveDate: tariff.effectiveDate,
            note: tariff.note || '',
            peaks: tariff.peaks || [],
            flats: tariff.flats || [],
            valleys: tariff.valleys || [],
            deepValleys: tariff.deepValleys || [],
            periodSummary,
            windowsNote: tariff.windowsNote || '',
        };
    }
    if (lookup.status === 'ok') {
        return {
            province: lookup.province,
            status: '已核验',
            usableAsDefault: true,
            message: '已核验到户电价，测算前仍须按合同或电费单核对',
            sourceTitle: tariff.source,
            sourceUrl: tariff.sourceUrl || '',
            effectiveDate: tariff.effectiveDate,
            peak: tariff.peak,
            flat: tariff.flat,
            valley: tariff.valley,
            peaks: tariff.peaks || [],
            flats: tariff.flats || [],
            valleys: tariff.valleys || [],
            deepValleys: tariff.deepValleys || [],
            periodSummary,
        };
    }
    return {
        province: lookup.province,
        status: lookup.status === 'market' ? '已取消固定分时' : '已核验分时政策',
        usableAsDefault: false,
        message: lookup.status === 'market'
            ? lookup.message
            : '已核验分时政策，但官方文件未给出全省统一到户电价绝对值，请手动输入',
        sourceTitle: tariff.source,
        sourceUrl: tariff.sourceUrl || '',
        effectiveDate: tariff.effectiveDate,
        peaks: tariff.peaks || [],
        flats: tariff.flats || [],
        valleys: tariff.valleys || [],
        deepValleys: tariff.deepValleys || [],
        note: tariff.note || lookup.message,
        coalBenchmarkPrice: tariff.coalBenchmarkPrice,
        periodSummary,
        windowsNote: tariff.windowsNote || '',
    };
}

export function buildSiteAssessment(input: SiteAssessmentInput) {
    const { lat, lng } = input;
    if (!Number.isFinite(lat) || !Number.isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180) {
        throw new Error('经纬度超出范围');
    }
    const station = resolveDomesticStation(lat, lng);
    const nearest = nearestLayerPoint(lat, lng);
    const province = normalizeProvince(input.province) || normalizeProvince(station?.province) || '';
    const city = (input.city || '').trim() || station?.city || '';
    const adminSource = input.province || input.city
        ? '地图逆地理编码或用户填写'
        : station
            ? '邻近省级离线样本匹配，不是测绘院行政区划成果'
            : '未能解析省市';
    const monthlyGhi = station
        ? ((station.monthly_ghi && station.monthly_ghi.length === 12)
            ? station.monthly_ghi.map((value) => Number(value.toFixed(1)))
            : station.monthly_daily_ghi.length === 12
                ? station.monthly_daily_ghi.map((value, index) => Number((value * [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][index]).toFixed(1)))
                : [])
        : [];
    return {
        disclaimer: SITE_ASSESSMENT_DISCLAIMER,
        kind: '选址辅助初评',
        location: {
            name: (input.name || '').trim(),
            lat: Number(lat.toFixed(6)),
            lng: Number(lng.toFixed(6)),
            province,
            city,
            adminSource,
        },
        resource: station ? {
            available: true,
            ghiAnnual: Number(station.ghi_annual.toFixed(1)),
            ghiUnit: '千瓦时/平方米·年',
            monthlyGhi,
            meanWind100m: Number((station.monthly_wind_100m.reduce((sum, value) => sum + value, 0) / 12).toFixed(2)),
            windUnit: '米/秒',
            monthlyWind100m: station.monthly_wind_100m.map((value) => Number(value.toFixed(2))),
            source: station.provenance,
            licenseNote: station.license_note,
            stationNote: station.station_note || `匹配${station.province}${station.city}`,
            updatedAt: RESOURCE_UPDATED,
            survey: false,
            surveyNote: '参考级数据，非现场勘测。以上为公开气候态或离线样本参考值，不是现场测风或地面辐照勘测结果',
            nearestSample: nearest ? {
                province: nearest.province,
                city: nearest.city,
                distanceKm: nearest.distanceKm,
            } : null,
        } : {
            available: false,
            message: '该坐标附近没有已加载的国内资源样本',
            source: '',
            updatedAt: RESOURCE_UPDATED,
            survey: false,
            nearestSample: nearest ? {
                province: nearest.province,
                city: nearest.city,
                distanceKm: nearest.distanceKm,
            } : null,
        },
        gridTariff: tariffBlock(province),
        gridConnection: { available: false, message: '暂无合规数据源' },
        landUse: { available: false, message: '暂无合规数据源' },
        fieldSurvey: {
            available: false,
            message: '本次初评不含现场勘测数值，不得当作测风塔、辐照仪或并网批复结论',
        },
    };
}

export function buildSiteAssessments(points: SiteAssessmentInput[]) {
    if (!points.length) throw new Error('请至少提供一个选点');
    if (points.length > 10) throw new Error('一次最多对比 10 个选点');
    return {
        disclaimer: SITE_ASSESSMENT_DISCLAIMER,
        kind: '多点选址辅助初评',
        items: points.map((point) => buildSiteAssessment(point)),
    };
}
