'use client';
/**
 * EnergyIQ — International Billing & Subscription Page
 *
 * Four tiers: Free / Pro / Team / Enterprise
 * Checkout stays closed until a USD price is published. No card number is collected here.
 * Stripe Tax auto-calculated
 * Monthly / Annual billing cycle (20% off annual)
 *
 * All copy in English. Uses CSS Variables for theming.
 */

import React, { useState } from 'react';
import {
  Button, Card, Badge, Switch,
} from '@energy-intelligence/ui-web';
import { cn } from '@energy-intelligence/ui-web';
import GlobalShell from '../components/GlobalShell';
import { PRICE_UNAVAILABLE, checkoutOffer, internationalPriceLabel } from '../lib/billing/internationalPrice';

// ── Types ──────────────────────────────────────────────

interface PlanTier {
  id: string;
  name: string;
  tagline: string;
  features: string[];
  highlight?: boolean;
  cta: string;
}

// ── Plan Data ──────────────────────────────────────────

const TIERS: PlanTier[] = [
  {
    id: 'free',
    name: 'Free',
    tagline: 'Get started with essential tools',
    features: [
      '5 AI interactions per day',
      '3 resource queries and calculations per day',
      '1 active project',
      '3 watermarked PDF exports per month',
      '7-day data retention',
    ],
    cta: 'Current Plan',
  },
  {
    id: 'pro',
    name: 'Pro',
    tagline: 'For independent analysts and consultants',
    features: [
      'Unlimited projects',
      '100 assessments / month',
      '15,000 AI queries / month',
      'Monte Carlo simulation',
      'ERCOT & CAISO LMP data',
      'Email support',
    ],
    highlight: true,
    cta: 'Upgrade to Pro',
  },
  {
    id: 'team',
    name: 'Team',
    tagline: 'For teams that collaborate',
    features: [
      'Everything in Pro',
      'Collaboration & sharing',
      'Role-based access (min 3 seats)',
      'Shared project workspace',
      'Advanced analytics dashboard',
      'Priority support',
    ],
    cta: 'Upgrade to Team',
  },
  {
    id: 'enterprise',
    name: 'Enterprise',
    tagline: 'For organizations at scale',
    features: [
      'Everything in Team',
      'REST API access',
      'Dedicated account manager',
      'Custom integrations',
    ],
    cta: 'Contact Sales',
  },
];

const VISIBLE_TIERS = process.env.NEXT_PUBLIC_SHOW_ENTERPRISE === '1'
  ? TIERS
  : TIERS.filter((tier) => tier.id !== 'enterprise');

const CheckoutClosedNote: React.FC = () => (
  <div className="p-4 rounded-[var(--radius-lg)] border border-[var(--border-default)] bg-[var(--bg-secondary)]">
    <p className="text-[14px] font-semibold text-[var(--text-primary)]">Pricing coming soon</p>
    <p className="mt-1 text-[12px] text-[var(--text-secondary)]">
      This page does not collect card numbers. Checkout stays closed until a USD price is published.
    </p>
  </div>
);

// ── Main Page ──────────────────────────────────────────

const BillingPage: React.FC<{ prices?: Record<string, string> }> = ({ prices }) => {
  const priceFor = (id: string) => prices?.[id] || internationalPriceLabel({ planId: id });
  const offer = checkoutOffer(priceFor('pro'));
  const [autoRenew, setAutoRenew] = useState(false);

  // Current plan mock
  const currentPlan = 'free';

  return (
    <GlobalShell title="Billing" breadcrumb={['EnergyIQ', 'Billing']}>
      <div className="max-w-[1200px] mx-auto space-y-8">

        {/* ── Header ── */}
        <header>
          <h1 className="text-[24px] font-bold text-[var(--text-primary)]">Billing & Subscription</h1>
          <p className="text-[13px] text-[var(--text-secondary)] mt-0.5">
            Manage your EnergyIQ subscription and payment method
          </p>
        </header>

        {/* ── Current Plan Summary ── */}
        <Card padding="lg">
          <div className="flex items-center justify-between">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className="text-[14px] font-semibold text-[var(--text-primary)]">Current Plan</span>
                <Badge color="brand">Free</Badge>
              </div>
              <p className="text-[13px] text-[var(--text-secondary)]">
                You are on the Free plan. Upgrade to unlock more features.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <span className="text-[12px] text-[var(--text-secondary)]">Auto-renew</span>
              <Switch checked={autoRenew && !offer.disabled} onChange={setAutoRenew} disabled={offer.disabled} />
            </div>
          </div>

          {/* Usage bar */}
          <div className="mt-4 pt-4 border-t border-[var(--border-default)] grid grid-cols-3 gap-4">
            <div>
              <div className="flex items-baseline justify-between mb-1">
                <span className="text-[12px] text-[var(--text-secondary)]">Projects</span>
                <span className="text-[13px] font-mono text-[var(--text-primary)]">0 / 1</span>
              </div>
              <div className="h-1.5 rounded-full bg-[var(--bg-secondary)] overflow-hidden">
                <div className="h-full rounded-full bg-[var(--color-brand-500)]" style={{ width: '0%' }} />
              </div>
            </div>
            <div>
              <div className="flex items-baseline justify-between mb-1">
                <span className="text-[12px] text-[var(--text-secondary)]">Calculations today</span>
                <span className="text-[13px] font-mono text-[var(--text-primary)]">0 / 3</span>
              </div>
              <div className="h-1.5 rounded-full bg-[var(--bg-secondary)] overflow-hidden">
                <div className="h-full rounded-full bg-[var(--color-warning)]" style={{ width: '0%' }} />
              </div>
            </div>
            <div>
              <div className="flex items-baseline justify-between mb-1">
                <span className="text-[12px] text-[var(--text-secondary)]">AI interactions today</span>
                <span className="text-[13px] font-mono text-[var(--text-primary)]">0 / 5</span>
              </div>
              <div className="h-1.5 rounded-full bg-[var(--bg-secondary)] overflow-hidden">
                <div className="h-full rounded-full bg-[var(--color-success)]" style={{ width: '0%' }} />
              </div>
            </div>
          </div>
        </Card>

        {/* ── Pricing Tiers ── */}
        <div className="grid grid-cols-4 gap-4">
          {VISIBLE_TIERS.map((tier) => {
            const price = priceFor(tier.id);
            const isCurrent = tier.id === currentPlan;

            return (
              <Card
                key={tier.id}
                padding="lg"
                className={cn(
                  'relative flex flex-col',
                  tier.highlight && 'border-2 border-[var(--color-brand-500)] ring-1 ring-[var(--color-brand-200)]'
                )}
              >
                {/* Popular badge */}
                {tier.highlight && (
                  <div className="absolute -top-3 left-1/2 -translate-x-1/2">
                    <Badge color="brand">★ Most Popular</Badge>
                  </div>
                )}

                {/* Plan name */}
                <h3 className="text-[18px] font-bold text-[var(--text-primary)]">{tier.name}</h3>
                <p className="text-[12px] text-[var(--text-secondary)] mt-1 min-h-[32px]">
                  {tier.tagline}
                </p>

                {/* Price */}
                <div className="py-4 border-b border-[var(--border-default)]">
                  <div className="text-[28px] font-bold text-[var(--text-primary)]">{price}</div>
                  <p className="text-[11px] text-[var(--text-tertiary)] mt-1">
                    {price === 'Free' ? 'No charge' : 'Per year, before tax'}
                  </p>
                </div>

                {/* Features */}
                <ul className="py-4 space-y-2 flex-1">
                  {tier.features.map((f, i) => (
                    <li key={i} className="flex items-start gap-2 text-[12px] text-[var(--text-secondary)]">
                      <svg className="w-3.5 h-3.5 mt-0.5 flex-shrink-0 text-[var(--color-success)]" viewBox="0 0 16 16" fill="none">
                        <path d="M3 8l3.5 3.5L13 5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                      </svg>
                      {f}
                    </li>
                  ))}
                </ul>

                {/* CTA */}
                <Button
                  variant={tier.highlight ? 'primary' : 'secondary'}
                  fullWidth
                  disabled={isCurrent}
                  className="mt-auto"
                >
                  {isCurrent ? '✓ Current Plan' : tier.cta}
                </Button>
              </Card>
            );
          })}
        </div>

        {/* ── Payment Method (Stripe) ── */}
        <Card title="Payment Method" padding="lg">
          <div className="grid grid-cols-2 gap-6">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <span className="text-[14px] font-semibold text-[var(--text-primary)]">Credit Card</span>
                <Badge color="info">Stripe</Badge>
              </div>
              {offer.disabled ? <CheckoutClosedNote /> : null}

              {/* Tax note */}
              <div className="mt-4 p-3 rounded-[var(--radius-md)] bg-[var(--bg-secondary)] border border-[var(--border-default)]">
                <div className="flex items-center gap-2 mb-1">
                  <svg width="14" height="14" viewBox="0 0 14 14" className="text-[var(--text-secondary)]">
                    <circle cx="7" cy="7" r="6" fill="none" stroke="currentColor" strokeWidth="1.2" />
                    <path d="M7 3v5M7 10v0.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
                  </svg>
                  <span className="text-[12px] font-medium text-[var(--text-primary)]">Tax</span>
                  <Badge color="neutral">Stripe Tax</Badge>
                </div>
                <p className="text-[11px] text-[var(--text-secondary)]">
                  Sales tax, VAT, and GST are automatically calculated based on your billing
                  address and applied at checkout via Stripe Tax.
                </p>
              </div>
            </div>

            {/* Order Summary */}
            <div>
              <h4 className="text-[14px] font-semibold text-[var(--text-primary)] mb-4">Order Summary</h4>
              <div className="p-4 rounded-[var(--radius-lg)] bg-[var(--bg-secondary)] space-y-3">
                <div className="flex justify-between text-[13px]">
                  <span className="text-[var(--text-secondary)]">Plan</span>
                  <span className="font-medium text-[var(--text-primary)]">Pro (Annual)</span>
                </div>
                <div className="flex justify-between text-[13px]">
                  <span className="text-[var(--text-secondary)]">Billing Cycle</span>
                  <span className="font-medium text-[var(--text-primary)]">Yearly</span>
                </div>
                <div className="flex justify-between text-[13px]">
                  <span className="text-[var(--text-secondary)]">Unit Price</span>
                  <span className="font-mono text-[var(--text-primary)]">{priceFor('pro')}</span>
                </div>
                <div className="flex justify-between text-[13px]">
                  <span className="text-[var(--text-secondary)]">Tax</span>
                  <span className="font-mono text-[var(--text-primary)]">{PRICE_UNAVAILABLE}</span>
                </div>
                <div className="pt-3 border-t border-[var(--border-default)] flex justify-between items-baseline">
                  <span className="text-[14px] font-semibold text-[var(--text-primary)]">Total</span>
                  <span className="text-[20px] font-bold font-mono text-[var(--color-brand-500)]">{priceFor('pro')}</span>
                </div>
                <p className="text-[10px] text-[var(--text-tertiary)] pt-1">
                  {offer.renewal}
                </p>
              </div>
              <Button variant="primary" fullWidth size="lg" className="mt-4" disabled={offer.disabled}>
                {offer.button}
              </Button>
            </div>
          </div>
        </Card>

        {/* ── Billing History ── */}
        <Card title="Billing History" padding="md">
          <table className="w-full">
            <thead>
              <tr className="border-b border-[var(--border-default)]">
                <th className="text-left py-2 px-2 text-[12px] font-medium text-[var(--text-secondary)]">Date</th>
                <th className="text-left py-2 px-2 text-[12px] font-medium text-[var(--text-secondary)]">Description</th>
                <th className="text-left py-2 px-2 text-[12px] font-medium text-[var(--text-secondary)]">Status</th>
                <th className="text-right py-2 px-2 text-[12px] font-medium text-[var(--text-secondary)]">Amount</th>
                <th className="text-right py-2 px-2 text-[12px] font-medium text-[var(--text-secondary)]">Receipt</th>
              </tr>
            </thead>
            <tbody>
              <tr className="border-b border-[var(--border-default)]">
                <td className="py-3 px-2 text-[13px] text-[var(--text-secondary)]">Jun 1, 2026</td>
                <td className="py-3 px-2 text-[13px] text-[var(--text-primary)]">Free Plan — No charge</td>
                <td className="py-3 px-2"><Badge color="neutral">N/A</Badge></td>
                <td className="py-3 px-2 text-right text-[13px] font-mono text-[var(--text-primary)]">No charge</td>
                <td className="py-3 px-2 text-right">
                  <Button variant="ghost" size="sm">—</Button>
                </td>
              </tr>
            </tbody>
          </table>
        </Card>

      </div>
    </GlobalShell>
  );
};

export default BillingPage;
