/** A value above 1 and at most 100 is a percent. The finance API wants a fraction. */
export function capacityFactorFraction(value: number): number {
  if (!Number.isFinite(value) || value < 0) return value;
  if (value > 1 && value <= 100) return value / 100;
  return value;
}
