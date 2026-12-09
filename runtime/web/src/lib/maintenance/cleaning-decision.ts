import { cleaningEconomics } from './cleaning-economics';
import { CleaningDecisionInput, CleaningDecision } from './types';

/**
 * 智能清洗决策系统
 */
function undecided(reason: string): CleaningDecision {
    const emptyWindow = { date: '', time: '', weather: '', temp: '' };
    return {
        soilingAssessment: {
            lastCleaningDays: 0,
            effectiveSoilingDays: 0,
            avgPm25: 0,
            tilt: 0,
            estimatedLoss: 0,
        },
        economicAnalysis: {
            currentDailyGen: 0,
            estimatedDailyGenAfterCleaning: 0,
            dailyGain: 0,
            monthlyGain: 0,
            monthlyRevenueGain: 0,
            cleaningCost: 0,
            downtimeLoss: 0,
            totalCost: 0,
        },
        recommendation: {
            shouldClean: false,
            reason,
            bestWindow: emptyWindow,
            avoidDates: [],
        },
        proTips: [],
        decided: false,
    } as CleaningDecision;
}

export async function recommendCleaning(input: CleaningDecisionInput): Promise<CleaningDecision> {
    const extra = input as CleaningDecisionInput & {
        soilingFractionPerDay?: unknown;
        dailyGenerationKwh?: unknown;
        pricePerKwh?: unknown;
        cleaningCost?: unknown;
    };
    const economics = cleaningEconomics({
        soilingFractionPerDay: extra.soilingFractionPerDay,
        dailyGenerationKwh: extra.dailyGenerationKwh,
        pricePerKwh: extra.pricePerKwh,
        cleaningCost: extra.cleaningCost,
    });
    if (!economics.ok) return undecided(economics.reason);

    const generation = Number(extra.dailyGenerationKwh);
    const cost = Number(extra.cleaningCost);
    const reason = `按给出的污损率，每天少发 ${economics.dailyLossKwh} kWh，约 ${economics.dailyRevenueLoss} 元。单次费用需要 ${economics.paybackDays} 天的少发电收入才能抵上。这里不代替你决定洗不洗。`;
    return {
        soilingAssessment: {
            lastCleaningDays: 0,
            effectiveSoilingDays: 0,
            avgPm25: 0,
            tilt: input.tilt ?? 0,
            estimatedLoss: Number(extra.soilingFractionPerDay) * 100,
        },
        economicAnalysis: {
            currentDailyGen: generation - economics.dailyLossKwh,
            estimatedDailyGenAfterCleaning: generation,
            dailyGain: economics.dailyLossKwh,
            monthlyGain: economics.dailyLossKwh * 30,
            monthlyRevenueGain: economics.dailyRevenueLoss * 30,
            cleaningCost: cost,
            downtimeLoss: 0,
            totalCost: cost,
        },
        recommendation: {
            shouldClean: false,
            reason,
            bestWindow: { date: '', time: '', weather: '', temp: '' },
            avoidDates: [],
        },
        proTips: [],
    };
}
