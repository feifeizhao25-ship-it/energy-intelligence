import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { describe, expect, it } from 'vitest';

import {
  PRICE_UNAVAILABLE,
  PRICING_COMING_SOON,
  USAGE_NOT_LOADED,
  checkoutOffer,
  internationalPriceLabel,
  pricePeriodNote,
  resolveInternationalPrice,
} from './internationalPrice';

const ROOT = join(dirname(fileURLToPath(import.meta.url)), '../../../../');

function stripeResponse(currency: string, amount = 41900) {
  return async () => ({
    ok: true,
    json: async () => ({ unit_amount: amount, currency }),
  }) as unknown as Response;
}

describe('international plan prices', () => {
  it('shows a configured USD Stripe Price and ignores a CNY registry amount', async () => {
    const label = await resolveInternationalPrice('pro', {
      env: { STRIPE_SECRET_KEY: 'sk_test', STRIPE_PRO_PRICE_ID: 'price_pro' },
      fetchImpl: stripeResponse('usd') as unknown as typeof fetch,
      registry: { yearly_cny: 1980, monthly_cny: 0 },
    });
    expect(label).toBe('USD 419.00');
  });

  it('uses a registry USD amount when Stripe is not configured', () => {
    expect(internationalPriceLabel({
      planId: 'team',
      registry: { currency: 'USD', yearly_usd_cents: 250000, yearly_cny: 16800 },
    })).toBe('USD 2,500.00');
  });

  it('says price unavailable when the Stripe Price is not USD or is missing', async () => {
    const cny = await resolveInternationalPrice('pro', {
      env: { STRIPE_SECRET_KEY: 'sk_test', STRIPE_PRO_PRICE_ID: 'price_pro' },
      fetchImpl: stripeResponse('cny') as unknown as typeof fetch,
      registry: { yearly_cny: 1980 },
    });
    expect(cny).toBe(PRICE_UNAVAILABLE);
    expect(internationalPriceLabel({ planId: 'enterprise', registry: { yearly_cny: 33000 } })).toBe(PRICE_UNAVAILABLE);
    const missing = await resolveInternationalPrice('pro', { env: {}, registry: null });
    expect(missing).toBe(PRICE_UNAVAILABLE);
  });

  it('closes checkout and names the amount and period only when a USD price exists', () => {
    const closed = checkoutOffer(PRICE_UNAVAILABLE);
    expect(closed.disabled).toBe(true);
    expect(closed.button).toBe(PRICING_COMING_SOON);
    expect(closed.renewal).toContain('Pricing coming soon');
    expect(closed.renewal).not.toMatch(/\d/);
    const open = checkoutOffer('USD 419.00', 'year');
    expect(open.disabled).toBe(false);
    expect(open.button).toBe('Subscribe with Stripe');
    expect(open.renewal).toContain('USD 419.00');
    expect(open.renewal).toContain('per year');
  });

  it('does not show a demo card or unlaunched enterprise benefits', () => {
    const page = readFileSync(join(ROOT, 'web-global/src/pages/BillingPage.tsx'), 'utf8');
    const copy = readFileSync(join(ROOT, 'web-global/src/components/pages/BillingPage.tsx'), 'utf8');
    for (const source of [page, copy]) {
      expect(source).not.toContain('1234');
      expect(source).not.toContain('John Doe');
      expect(source).not.toContain('SSO / SAML');
      expect(source).not.toContain('99.9% SLA');
      expect(source).toContain('Pricing coming soon');
      expect(source).toContain('disabled={offer.disabled}');
    }
  });

  it('does not show a billing period or a usage cap when no USD price is published', () => {
    expect(pricePeriodNote('Free')).toBe('No charge');
    expect(pricePeriodNote('USD 419.00')).toBe('Per year, before tax');
    expect(pricePeriodNote(PRICE_UNAVAILABLE)).toBe('No billing period is shown until a USD price is published.');
    expect(USAGE_NOT_LOADED).not.toMatch(/\d/);
    const page = readFileSync(join(dirname(fileURLToPath(import.meta.url)), '../../pages/BillingPage.tsx'), 'utf8');
    expect(page).not.toContain('0 / 5');
    expect(page).toContain('pricePeriodNote(price)');
  });

  it('keeps the free plan free and leaves the domestic checkout in yuan', () => {
    expect(internationalPriceLabel({ planId: 'free', registry: { yearly_cny: 0 } })).toBe('Free');
    const registry = JSON.parse(readFileSync(join(ROOT, 'runtime/backend/data/entitlements.json'), 'utf8'));
    expect(registry.tiers.pro.price.yearly_cny).toBe(1980);
    const checkout = readFileSync(join(ROOT, 'runtime/web/src/app/(dashboard)/checkout/checkout-client.tsx'), 'utf8');
    expect(checkout).toContain('¥${amount}');
    expect(checkout).toContain('支付宝支付 ¥${amount}');
  });
});
