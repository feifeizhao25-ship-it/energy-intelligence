/** 停机损失只按调用方给出的装机、小时、容量系数和电价计算。 */

export const DOWNTIME_MISSING = '缺少装机、停机小时、容量系数或电价，不算停机损失。';

function positive(value: unknown, allowZero = false): number | null {
  const number = typeof value === 'number' ? value : Number(value);
  if (!Number.isFinite(number)) return null;
  if (allowZero ? number < 0 : number <= 0) return null;
  return number;
}

export function downtimeLoss(input: {
  capacityKw?: unknown;
  hours?: unknown;
  capacityFactor?: unknown;
  pricePerKwh?: unknown;
}): { ok: true; kwh: number; lossYuan: number } | { ok: false; reason: string } {
  const capacityKw = positive(input.capacityKw);
  const hours = positive(input.hours);
  const capacityFactor = positive(input.capacityFactor);
  const pricePerKwh = positive(input.pricePerKwh, true);
  if (capacityKw == null || hours == null || capacityFactor == null || pricePerKwh == null || capacityFactor > 1) {
    return { ok: false, reason: DOWNTIME_MISSING };
  }
  const kwh = capacityKw * capacityFactor * hours;
  return { ok: true, kwh, lossYuan: kwh * pricePerKwh };
}
