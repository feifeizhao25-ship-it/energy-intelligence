/** No invented wholesale or PPA figures. The dashboard says the feed is not connected. */
export const MARKET_NOT_CONNECTED =
  'Market prices are not connected. No price or percent change is shown.';

export const DASHBOARD_KPIS = [
  { label: 'Total Capacity', value: '—', unit: 'MW' },
  { label: 'Avg IRR', value: '—', unit: '%' },
  { label: 'Projects', value: '0', unit: '' },
  { label: 'CO₂ Avoided', value: '—', unit: 'M tons' },
] as const;

export function dashboardShowsNoInventedPrice(text: string): boolean {
  return !/\$\s*\d/.test(text) && !/\d+(?:\.\d+)?%/.test(text);
}
