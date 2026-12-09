/** 清洗是否划算，只按调用方给出的污损率、日发电量、电价和单次费用计算。 */

export const CLEANING_UNDECIDED = '缺少污损率、日发电量、电价或单次清洗费用，不判断该不该清洗。';

function positive(value: unknown): number | null {
    const number = typeof value === 'number' ? value : Number(value);
    if (!Number.isFinite(number) || number <= 0) return null;
    return number;
}

export function cleaningEconomics(input: {
    soilingFractionPerDay?: unknown;
    dailyGenerationKwh?: unknown;
    pricePerKwh?: unknown;
    cleaningCost?: unknown;
}): { ok: false; reason: string } | { ok: true; dailyLossKwh: number; dailyRevenueLoss: number; paybackDays: number } {
    const soiling = positive(input.soilingFractionPerDay);
    const generation = positive(input.dailyGenerationKwh);
    const price = positive(input.pricePerKwh);
    const cost = positive(input.cleaningCost);
    if (soiling == null || generation == null || price == null || cost == null || soiling >= 1) {
        return { ok: false, reason: CLEANING_UNDECIDED };
    }
    const dailyLossKwh = generation * soiling;
    const dailyRevenueLoss = dailyLossKwh * price;
    return {
        ok: true,
        dailyLossKwh,
        dailyRevenueLoss,
        paybackDays: dailyRevenueLoss > 0 ? cost / dailyRevenueLoss : Number.POSITIVE_INFINITY,
    };
}
