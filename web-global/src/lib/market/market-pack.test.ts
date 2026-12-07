import { describe, expect, it } from 'vitest';
import { MARKET_PACK, marketPackSummary } from './market-pack';

describe('market pack', () => {
  it('stays English and does not include prices, tax rates or legal text', () => {
    expect(MARKET_PACK.defaultLanguage).toBe('en');
    expect(MARKET_PACK.cookieBannerEnabled).toBe(false);
    expect(MARKET_PACK.pricesIncluded).toBe(false);
    expect(MARKET_PACK.taxRatesIncluded).toBe(false);
    expect(MARKET_PACK.legalTextIncluded).toBe(false);
    const summary = marketPackSummary();
    expect(summary).toContain('No prices');
    expect(summary).not.toMatch(/[\u3400-\u9fff]/);
    expect(summary).not.toMatch(/\d/);
  });
});
