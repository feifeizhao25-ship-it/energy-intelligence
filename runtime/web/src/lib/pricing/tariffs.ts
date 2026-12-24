/**
 * 全站唯一的省级电价参考表。
 *
 * 规则：
 * - 不编造数字。只有 verified-tariffs.json 里带官方来源链接和生效日期的条目才算已核验。
 * - 官方文件只公布分时时段或浮动比例、没有全省统一到户电价绝对值的，展示来源与时段，但不作为默认测算电价。
 * - 待审核或无来源的旧固定数值不得作为已核验默认测算依据。
 * - 已取消固定分时的省份不输出写死的峰谷时段，测算须由用户输入合同电价。
 * - 查不到的省份返回「暂无该省数据」，绝不按北京或其他省份兜底。
 */

import verifiedTariffStore from '@/data/verified-tariffs.json';

export type TouStatus = 'fixed' | 'market';
export type VerificationStatus = 'verified' | '待审核' | 'unverified';

export interface TimeWindow { start: number; end: number }

export interface ProvinceTariff {
    province: string;
    touStatus: TouStatus;
    peak?: number;
    flat?: number;
    valley?: number;
    sharp?: number;
    deepValley?: number;
    retailPrice?: number;
    coalBenchmarkPrice?: number;
    peaks?: TimeWindow[];
    flats?: TimeWindow[];
    valleys?: TimeWindow[];
    deepValleys?: TimeWindow[];
    residential?: { peak: number; flat: number; valley: number };
    source: string;
    sourceUrl?: string | null;
    sourceVerified: boolean;
    verificationStatus: VerificationStatus;
    effectiveDate: string | null;
    asOf: string | null;
    windowsNote?: string;
    note?: string;
}

export const TOU_REFORM_BASIS = '《电力中长期市场基本规则》（发改能源规〔2025〕1656 号），2026-03-01 起';
export const MARKET_TOU_NOTICE = '已取消固定分时，按市场化交易价格测算，请输入合同电价';
export const NO_PROVINCE_DATA = '暂无该省数据';
export const NO_VERIFIED_DEFAULT = '该省暂无已核验默认电价，请手动输入峰谷电价，或选择有已核验电价的参考省份';
export const PRICE_STALE_DAYS = 90;
export const PRICE_STALE_NOTE = '可能已变化，请以最新文件为准';

export const COAL_BENCHMARK_NOTE = '燃煤发电基准价取自已核验的官方文件；未核验省份请自行填写';

export const NEW_ENERGY_FEED_IN_BASIS = '发改价格〔2025〕136 号后新能源上网电价走市场化：上网电量参与市场交易，另按「机制电价」差价结算（存量项目不高于当地燃煤发电基准价，增量项目由各省竞价确定）。本站未收录各省机制电价，默认值取燃煤发电基准价作参考，请按你的机制电价或合同价填写。';

export function sourceStatusLabel(t: Pick<ProvinceTariff, 'sourceVerified' | 'verificationStatus'>): string {
    if (t.verificationStatus === 'verified' && t.sourceVerified) return '来源已核实';
    if (t.verificationStatus === '待审核') return '待审核';
    return '来源待核实';
}

function marketProvince(province: string, note?: string): ProvinceTariff {
    return {
        province,
        touStatus: 'market',
        source: TOU_REFORM_BASIS,
        sourceUrl: null,
        sourceVerified: true,
        verificationStatus: 'verified',
        effectiveDate: '2026-03-01',
        asOf: null,
        note,
    };
}

type StoreRow = {
    province?: string;
    verificationStatus?: string;
    sourceTitle?: string;
    sourceUrl?: string;
    asOf?: string;
    effectiveDate?: string | null;
    touStatus?: TouStatus;
    peak?: number;
    flat?: number;
    valley?: number;
    sharp?: number;
    deepValley?: number;
    coalBenchmarkPrice?: number;
    peaks?: TimeWindow[];
    flats?: TimeWindow[];
    valleys?: TimeWindow[];
    deepValleys?: TimeWindow[];
    windowsNote?: string;
    note?: string;
};

function asStatus(value: string | undefined): VerificationStatus {
    if (value === 'verified' || value === '待审核') return value;
    return 'unverified';
}

function fromStoreRow(row: StoreRow): ProvinceTariff | null {
    const province = String(row.province || '').trim();
    if (!province) return null;
    const verificationStatus = asStatus(row.verificationStatus);
    const sourceUrl = String(row.sourceUrl || '').trim() || null;
    const sourceVerified = verificationStatus === 'verified' && Boolean(sourceUrl);
    return {
        province,
        touStatus: row.touStatus === 'market' ? 'market' : 'fixed',
        peak: typeof row.peak === 'number' ? row.peak : undefined,
        flat: typeof row.flat === 'number' ? row.flat : undefined,
        valley: typeof row.valley === 'number' ? row.valley : undefined,
        sharp: typeof row.sharp === 'number' ? row.sharp : undefined,
        deepValley: typeof row.deepValley === 'number' ? row.deepValley : undefined,
        coalBenchmarkPrice: typeof row.coalBenchmarkPrice === 'number' ? row.coalBenchmarkPrice : undefined,
        peaks: row.peaks,
        flats: row.flats,
        valleys: row.valleys,
        deepValleys: row.deepValleys,
        source: row.sourceTitle || (sourceVerified ? '官方公开文件' : '来源待核实'),
        sourceUrl,
        sourceVerified,
        verificationStatus,
        effectiveDate: row.effectiveDate ?? null,
        asOf: row.asOf ?? null,
        windowsNote: row.windowsNote,
        note: row.note,
    };
}

function buildTariffs(): Record<string, ProvinceTariff> {
    const table: Record<string, ProvinceTariff> = {};
    const rows = Array.isArray((verifiedTariffStore as { rows?: StoreRow[] }).rows)
        ? (verifiedTariffStore as { rows: StoreRow[] }).rows
        : [];
    for (const row of rows) {
        const item = fromStoreRow(row);
        if (item) table[item.province] = item;
    }
    for (const province of ['河北', '贵州', '湖北', '陕西', '吉林', '云南', '重庆', '辽宁', '河南']) {
        if (!table[province]) {
            table[province] = marketProvince(
                province,
                province === '河北' ? '河北南网已取消固定分时；冀北电网未核实。测算请填写合同电价或市场价。' : undefined,
            );
        }
    }
    return table;
}

/** 主逻辑载入 verified-tariffs.json；空表不会被当成已核验电价。 */
export const TARIFFS: Record<string, ProvinceTariff> = buildTariffs();

export function verifiedTariffStoreLoaded(): boolean {
    return Boolean((verifiedTariffStore as { loaded?: boolean }).loaded) && Object.keys(TARIFFS).length > 0;
}

export function normalizeProvince(name: string | null | undefined): string {
    const raw = String(name ?? '').trim();
    if (!raw) return '';
    if (raw.startsWith('河北')) return '河北';
    return raw.replace(/(壮族|回族|维吾尔)?自治区$|特别行政区$|省$|市$/, '');
}

export function averageRetailPrice(t: ProvinceTariff): number | undefined {
    if (typeof t.retailPrice === 'number') return t.retailPrice;
    if (typeof t.peak === 'number' && typeof t.flat === 'number' && typeof t.valley === 'number') {
        return Number(((t.peak * 4 + t.flat * 8 + t.valley * 12) / 24).toFixed(4));
    }
    return undefined;
}

export function hasVerifiedDefaultPrices(t: ProvinceTariff): boolean {
    return t.verificationStatus === 'verified'
        && t.sourceVerified
        && typeof t.peak === 'number'
        && typeof t.flat === 'number'
        && typeof t.valley === 'number';
}

function asOfEnd(asOf: string): Date | null {
    const m = /^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$/.exec(asOf);
    if (!m) return null;
    const y = Number(m[1]);
    if (m[3]) return new Date(Date.UTC(y, Number(m[2]) - 1, Number(m[3])));
    if (m[2]) return new Date(Date.UTC(y, Number(m[2]), 0));
    return new Date(Date.UTC(y, 11, 31));
}

export interface TariffFreshness {
    label: string;
    stale: boolean;
    staleNote: string | null;
}

export function tariffFreshness(asOf: string | null | undefined, now: Date = new Date()): TariffFreshness {
    if (!asOf) return { label: '电价数据截至：未标注', stale: true, staleNote: PRICE_STALE_NOTE };
    const end = asOfEnd(asOf);
    const shown = asOf.length >= 7 ? asOf.slice(0, 7) : `${asOf} 年`;
    if (!end) return { label: `电价数据截至 ${asOf}`, stale: true, staleNote: PRICE_STALE_NOTE };
    const stale = (now.getTime() - end.getTime()) / 86_400_000 > PRICE_STALE_DAYS;
    return { label: `电价数据截至 ${shown}`, stale, staleNote: stale ? PRICE_STALE_NOTE : null };
}

export type TariffLookup =
    | { status: 'ok'; province: string; tariff: ProvinceTariff; retailPrice: number; freshness: TariffFreshness }
    | { status: 'market'; province: string; tariff: ProvinceTariff; message: string }
    | { status: 'unverified'; province: string; tariff: ProvinceTariff; message: string }
    | { status: 'missing'; province: string; message: string };

export function lookupTariff(provinceName: string | null | undefined, now: Date = new Date()): TariffLookup {
    const province = normalizeProvince(provinceName);
    const tariff = TARIFFS[province];
    if (!tariff) return { status: 'missing', province: province || String(provinceName ?? ''), message: NO_PROVINCE_DATA };
    if (tariff.touStatus === 'market') {
        return { status: 'market', province, tariff, message: `${province}${MARKET_TOU_NOTICE}（依据${TOU_REFORM_BASIS}）` };
    }
    if (!hasVerifiedDefaultPrices(tariff)) {
        const statusLabel = tariff.verificationStatus === '待审核' ? '待审核' : '未核验到户电价';
        return {
            status: 'unverified',
            province,
            tariff,
            message: `${province}${NO_VERIFIED_DEFAULT}（${statusLabel}${tariff.sourceUrl ? `，来源：${tariff.sourceUrl}` : ''}）`,
        };
    }
    const retailPrice = averageRetailPrice(tariff);
    if (retailPrice === undefined) {
        return { status: 'unverified', province, tariff, message: `${province}${NO_VERIFIED_DEFAULT}` };
    }
    return { status: 'ok', province, tariff, retailPrice, freshness: tariffFreshness(tariff.asOf, now) };
}

export interface TariffDisclosure {
    province: string;
    source: string;
    sourceUrl: string | null;
    sourceVerified: boolean;
    sourceStatus: string;
    verificationStatus: VerificationStatus;
    effectiveDate: string | null;
    asOf: string | null;
    freshness: TariffFreshness;
    peaks?: TimeWindow[];
    flats?: TimeWindow[];
    valleys?: TimeWindow[];
    deepValleys?: TimeWindow[];
    windowsNote?: string;
}

export function tariffDisclosure(t: ProvinceTariff, now: Date = new Date()): TariffDisclosure {
    return {
        province: t.province,
        source: t.source,
        sourceUrl: t.sourceUrl ?? null,
        sourceVerified: t.sourceVerified,
        sourceStatus: sourceStatusLabel(t),
        verificationStatus: t.verificationStatus,
        effectiveDate: t.effectiveDate,
        asOf: t.asOf,
        freshness: tariffFreshness(t.asOf, now),
        peaks: t.peaks,
        flats: t.flats,
        valleys: t.valleys,
        deepValleys: t.deepValleys,
        windowsNote: t.windowsNote,
    };
}

export function unverifiedPriceProvinceCount(): number {
    return Object.values(TARIFFS).filter(t => t.touStatus === 'fixed' && !hasVerifiedDefaultPrices(t)).length;
}

export function provincesWithPrices(): string[] {
    return Object.values(TARIFFS).filter(t => t.touStatus === 'fixed' && hasVerifiedDefaultPrices(t)).map(t => t.province);
}

export function provincesWithOfficialPolicy(): string[] {
    return Object.values(TARIFFS).filter(t => t.touStatus === 'fixed' && t.sourceVerified).map(t => t.province);
}

export class TariffUnavailableError extends Error {
    constructor(public readonly lookup: Exclude<TariffLookup, { status: 'ok' }>) {
        super(lookup.message);
        this.name = 'TariffUnavailableError';
    }
}

export function priceAsOfText(pricing?: {
    asOfLabel?: string | null; staleNote?: string | null; source?: string | null;
    values?: Record<string, number> | null; sourceStatus?: string | null; province?: string | null;
    sourceUrl?: string | null; effectiveDate?: string | null;
} | null): string {
    const used = pricing?.values && Object.keys(pricing.values).length
        ? Object.entries(pricing.values).map(([k, v]) => `${k} ${v} 元/度`).join('、')
        : '';
    if (!pricing || !pricing.asOfLabel) {
        if (used && pricing?.sourceStatus === '用户输入') return `电价：${used}（你填写的数值${pricing.province ? `，省份：${pricing.province}` : ''}）`;
        return '电价：用户输入或测算默认值，未使用省级电价表';
    }
    const stale = pricing.staleNote ? `，${pricing.staleNote}` : '';
    const src = pricing.source?.trim();
    const source = src ? (src.startsWith('来源') ? `（${src}）` : `（来源：${src}）`) : '';
    const link = pricing.sourceUrl ? ` 官方来源：${pricing.sourceUrl}` : '';
    const effective = pricing.effectiveDate ? `，生效日期 ${pricing.effectiveDate}` : '';
    return `${used ? `电价：${used}；` : ''}${pricing.asOfLabel}${stale}${source}${effective}${link}`;
}
