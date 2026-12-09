/** A credit is shown only for a rate the person typed. No statute rate is assumed. */
export function illustrativeCredit(
  capexRaw: string,
  rateRaw: string,
): { rate: number; credit: number; net: number } | null {
  const capex = Number(String(capexRaw).replace(/[^0-9.]/g, ''));
  const rate = Number(rateRaw);
  if (!(capex > 0) || !Number.isFinite(rate) || rate < 0) return null;
  const credit = capex * rate;
  return { rate, credit, net: Math.max(capex - credit, 0) };
}
