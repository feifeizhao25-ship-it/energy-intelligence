/** EnergyIQ market pack. Prices, tax rates and legal texts stay unset. */
export const MARKET_PACK = {
  id: 'intl',
  languages: ['en'],
  defaultLanguage: 'en',
  cookieBannerEnabled: false,
  pricesIncluded: false,
  taxRatesIncluded: false,
  legalTextIncluded: false,
} as const;

export function marketPackSummary(): string {
  return 'Market pack: English. The cookie banner is off. No prices, tax rates or legal text are included.';
}
