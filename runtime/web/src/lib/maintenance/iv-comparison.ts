/** IV 偏差只在铭牌、实测、辐照和温度都由调用方给出时计算。 */

export const IV_NEEDS_NAMEPLATE = '缺少铭牌参数、实测值或测试辐照和温度，不做偏差。';

const POSITIVE = [
    'voc_nom', 'isc_nom', 'vmp_nom', 'imp_nom', 'pmax_nom',
    'voc_meas', 'isc_meas', 'vmp_meas', 'imp_meas', 'pmax_meas',
    'irradiance',
] as const;

function positive(value: unknown): number | null {
    const number = typeof value === 'number' ? value : Number(value);
    if (!Number.isFinite(number) || number <= 0) return null;
    return number;
}

export function ivComparison(input: Record<string, unknown>): {
    ok: false;
    reason: string;
} | {
    ok: true;
    rows: { param: string; nominal: number; measured: number; deviation: number }[];
    irradiance: number;
    temperature: number;
} {
    const values: Record<string, number> = {};
    for (const key of POSITIVE) {
        const number = positive(input[key]);
        if (number == null) return { ok: false, reason: IV_NEEDS_NAMEPLATE };
        values[key] = number;
    }
    const temperature = typeof input.temperature === 'number' ? input.temperature : Number(input.temperature);
    if (!Number.isFinite(temperature)) return { ok: false, reason: IV_NEEDS_NAMEPLATE };
    const pairs = [
        ['Voc', 'voc_nom', 'voc_meas'],
        ['Isc', 'isc_nom', 'isc_meas'],
        ['Pmax', 'pmax_nom', 'pmax_meas'],
    ] as const;
    return {
        ok: true,
        irradiance: values.irradiance,
        temperature,
        rows: pairs.map(([param, nominalKey, measuredKey]) => {
            const nominal = values[nominalKey];
            const measured = values[measuredKey];
            return { param, nominal, measured, deviation: (measured - nominal) / nominal };
        }),
    };
}
