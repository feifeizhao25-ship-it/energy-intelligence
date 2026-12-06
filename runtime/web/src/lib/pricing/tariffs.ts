/**
 * 全站唯一的省级电价参考表。
 *
 * 以前有三张表：lib/crawler/price-crawler.ts（2025-12 分时价）、lib/policy/electricity-price.ts
 * （注释「2024 年」，含峰谷时段与上网电价）、lib/ai/tools.ts（AI 工具里的「模拟返回」，查不到一律按北京）。
 * 同一次光伏测算会在两张表之间取到不同的江苏谷价（0.31 vs 0.25）。现在合并为这一张，
 * 价格、截至日期以原 price-crawler 表为准；其余字段保留原表数字，并如实标注来源。
 *
 * 规则：
 * - 不编造数字。原表没有附文件的，source 写「来源待核实」，sourceVerified = false。
 * - 已取消固定分时的省份（《电力中长期市场基本规则》发改能源规〔2025〕1656 号，2026-03-01 起）
 *   不输出写死的峰谷时段，测算须由用户输入合同电价。
 * - 查不到的省份返回「暂无该省数据」，绝不按北京或其他省份兜底。
 * - asOf 为「数据截至」日期，可为 YYYY / YYYY-MM / YYYY-MM-DD；超过 90 天提示可能已变化。
 */

export type TouStatus = 'fixed' | 'market';

export interface TimeWindow { start: number; end: number }

export interface ProvinceTariff {
    province: string;
    /** fixed = 仍执行固定峰谷时段；market = 已取消固定分时，按市场化交易价格 */
    touStatus: TouStatus;
    /** 工商业分时电价（元/kWh） */
    peak?: number;
    flat?: number;
    valley?: number;
    sharp?: number;
    /** 工商业平均购电电价（元/kWh）。仅当原表直接给出时才有；否则由分时价按 峰4:平8:谷12 小时加权得出 */
    retailPrice?: number;
    /**
     * 燃煤发电基准价（元/kWh），原表标为「脱硫煤标杆上网电价」——该叫法 2020 年起已改为「燃煤发电基准价」。
     * 数值沿用原表、来源待核实。它不是新能源的上网电价：发改价格〔2025〕136 号后新能源上网电价走市场化，
     * 这里只作为存量项目机制电价的参考上限，见 NEW_ENERGY_FEED_IN_BASIS。
     */
    coalBenchmarkPrice?: number;
    /** 固定分时时段（小时），仅 touStatus = fixed 时有 */
    peaks?: TimeWindow[];
    valleys?: TimeWindow[];
    /** 居民电价（元/kWh），仅部分省份有 */
    residential?: { peak: number; flat: number; valley: number };
    /** 依据文件名/文号；没有的写「来源待核实（…）」 */
    source: string;
    sourceVerified: boolean;
    /** 文件生效日期，未知为 null */
    effectiveDate: string | null;
    /** 数据截至（YYYY / YYYY-MM / YYYY-MM-DD），未标注为 null */
    asOf: string | null;
    note?: string;
}

export const TOU_REFORM_BASIS = '《电力中长期市场基本规则》（发改能源规〔2025〕1656 号），2026-03-01 起';
export const MARKET_TOU_NOTICE = '已取消固定分时，按市场化交易价格测算，请输入合同电价';
export const NO_PROVINCE_DATA = '暂无该省数据';
export const PRICE_STALE_DAYS = 90;
export const PRICE_STALE_NOTE = '可能已变化，请以最新文件为准';

/**
 * 燃煤发电基准价的说明，只在涉及上网电价（风电、光伏余电上网）时显示；储能、分时电价与它无关，不显示。
 * （原表把它叫「脱硫煤标杆上网电价」，2020 年起改称燃煤发电基准价。）
 */
export const COAL_BENCHMARK_NOTE = '燃煤发电基准价沿用原参考电价表数值，来源待核实';

/**
 * 新能源上网电价说明（发改价格〔2025〕136 号）：新能源上网电量原则上全部进入电力市场，上网电价由市场交易形成；
 * 同时建立「机制电价」差价结算：存量项目机制电价衔接现行政策、不高于当地燃煤发电基准价，增量项目机制电价由各省竞价确定。
 * 本表没有收录各省机制电价与市场成交价，测算里的「上网电价」默认取燃煤发电基准价作参考，用户应按实际（机制电价或合同/市场价）填写。
 */
export const NEW_ENERGY_FEED_IN_BASIS = '发改价格〔2025〕136 号后新能源上网电价走市场化：上网电量参与市场交易，另按「机制电价」差价结算（存量项目不高于当地燃煤发电基准价，增量项目由各省竞价确定）。本站未收录各省机制电价，默认值取燃煤发电基准价作参考，请按你的机制电价或合同价填写。';

/** 「来源待核实」等状态，用于页面原样显示 */
export function sourceStatusLabel(t: Pick<ProvinceTariff, 'sourceVerified'>): string {
    return t.sourceVerified ? '来源已核实' : '待核实';
}

/** 未核实的省不放价格。测算必须改由用户填写，界面只标「待核实」。 */
export function unverifiedProvince(province: string): ProvinceTariff {
    return {
        province,
        touStatus: 'fixed',
        source: '待核实',
        sourceVerified: false,
        effectiveDate: null,
        asOf: null,
        note: '代理购电价和分时时段尚未核实，请填写合同电价。',
    };
}

const UNVERIFIED_PROVINCES = [
    '北京', '天津', '河北', '山西', '内蒙古', '辽宁', '吉林', '黑龙江',
    '上海', '江苏', '浙江', '安徽', '福建', '江西', '山东', '河南',
    '湖北', '湖南', '广东', '广西', '海南', '重庆', '四川', '贵州',
    '云南', '西藏', '陕西', '甘肃', '青海', '宁夏', '新疆',
];

export const TARIFFS: Record<string, ProvinceTariff> = Object.fromEntries(
    UNVERIFIED_PROVINCES.map((province) => [province, unverifiedProvince(province)]),
);

/** 「江苏省」「北京市」「河北南网」「广西壮族自治区」→ 表里的键 */
export function normalizeProvince(name: string | null | undefined): string {
    const raw = String(name ?? '').trim();
    if (!raw) return '';
    if (raw.startsWith('河北')) return '河北';
    return raw.replace(/(壮族|回族|维吾尔)?自治区$|特别行政区$|省$|市$/, '');
}

/** 由分时价按 峰4:平8:谷12 小时加权得到工商业平均电价（与 calculateAveragePrice 口径一致）。缺分项时返回 undefined。 */
export function averageRetailPrice(t: ProvinceTariff): number | undefined {
    if (typeof t.retailPrice === 'number') return t.retailPrice;
    if (typeof t.peak === 'number' && typeof t.flat === 'number' && typeof t.valley === 'number') {
        return Number(((t.peak * 4 + t.flat * 8 + t.valley * 12) / 24).toFixed(4));
    }
    return undefined;
}

/** 把 asOf 的结束时刻作为「截至」时刻（只写年份的按年末算，只写月份的按月末算）。 */
function asOfEnd(asOf: string): Date | null {
    const m = /^(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?$/.exec(asOf);
    if (!m) return null;
    const y = Number(m[1]);
    if (m[3]) return new Date(Date.UTC(y, Number(m[2]) - 1, Number(m[3])));
    if (m[2]) return new Date(Date.UTC(y, Number(m[2]), 0));
    return new Date(Date.UTC(y, 11, 31));
}

export interface TariffFreshness {
    /** 例：「电价数据截至 2025-12」 */
    label: string;
    stale: boolean;
    /** stale 时为「可能已变化，请以最新文件为准」 */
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
    if (!tariff.sourceVerified || averageRetailPrice(tariff) === undefined) {
        return { status: 'unverified', province, tariff, message: `${province}电价待核实，请填写合同电价` };
    }
    const retailPrice = averageRetailPrice(tariff);
    if (retailPrice === undefined) return { status: 'missing', province, message: NO_PROVINCE_DATA };
    return { status: 'ok', province, tariff, retailPrice, freshness: tariffFreshness(tariff.asOf, now) };
}

/** 收录了价格（可用于测算）的省份 */
/** 页面展示用：每省电价的来源、核验状态与截至日期（不编造数字，只如实标注）。 */
export interface TariffDisclosure {
    province: string;
    source: string;
    sourceVerified: boolean;
    sourceStatus: string;
    effectiveDate: string | null;
    asOf: string | null;
    freshness: TariffFreshness;
}

export function tariffDisclosure(t: ProvinceTariff, now: Date = new Date()): TariffDisclosure {
    return {
        province: t.province,
        source: t.source,
        sourceVerified: t.sourceVerified,
        sourceStatus: sourceStatusLabel(t),
        effectiveDate: t.effectiveDate,
        asOf: t.asOf,
        freshness: tariffFreshness(t.asOf, now),
    };
}

/** 有固定分时参考价的省份中，来源未核实的数量（首页统计需如实标注）。 */
export function unverifiedPriceProvinceCount(): number {
    return Object.values(TARIFFS).filter(t => t.touStatus === 'fixed' && averageRetailPrice(t) !== undefined && !t.sourceVerified).length;
}

export function provincesWithPrices(): string[] {
    return Object.values(TARIFFS).filter(t => t.touStatus === 'fixed' && averageRetailPrice(t) !== undefined).map(t => t.province);
}

/** 测算无法取到电价时抛出，message 是可直接给用户看的中文 */
export class TariffUnavailableError extends Error {
    constructor(public readonly lookup: Exclude<TariffLookup, { status: 'ok' }>) {
        super(lookup.message);
        this.name = 'TariffUnavailableError';
    }
}

/** 结果页、报告统一的电价时效说明 */
export function priceAsOfText(pricing?: {
    asOfLabel?: string | null; staleNote?: string | null; source?: string | null;
    /** 风电/储能接口返回：本次实际用的电价、来源状态 */
    values?: Record<string, number> | null; sourceStatus?: string | null; province?: string | null;
} | null): string {
    const used = pricing?.values && Object.keys(pricing.values).length
        ? Object.entries(pricing.values).map(([k, v]) => `${k} ${v} 元/度`).join('、')
        : '';
    if (!pricing || !pricing.asOfLabel) {
        if (used && pricing?.sourceStatus === '用户输入') return `电价：${used}（你填写的数值${pricing.province ? `，省份：${pricing.province}` : ''}）`;
        return '电价：用户输入或测算默认值，未使用省级电价表';
    }
    const stale = pricing.staleNote ? `，${pricing.staleNote}` : '';
    // 来源本身以「来源」开头时不再前缀「来源：」，避免「来源：来源待核实」
    const src = pricing.source?.trim();
    const source = src ? (src.startsWith('来源') ? `（${src}）` : `（来源：${src}）`) : '';
    return `${used ? `电价：${used}；` : ''}${pricing.asOfLabel}${stale}${source}`;
}
