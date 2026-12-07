import { describe, expect, it } from 'vitest';

import { DASHBOARD_KPIS, MARKET_NOT_CONNECTED, dashboardShowsNoInventedPrice } from './not-connected';

describe('dashboard market card', () => {
  it('does not carry a price or a percent change', () => {
    const shown = [MARKET_NOT_CONNECTED, ...DASHBOARD_KPIS.map((item) => `${item.label} ${item.value} ${item.unit}`)].join('\n');
    expect(dashboardShowsNoInventedPrice(shown)).toBe(true);
    expect(MARKET_NOT_CONNECTED).not.toMatch(/\d/);
    expect(DASHBOARD_KPIS.every((item) => item.value === '—' || item.value === '0')).toBe(true);
  });
});
