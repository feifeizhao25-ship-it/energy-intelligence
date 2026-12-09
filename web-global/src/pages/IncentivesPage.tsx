'use client';
/**
 * EnergyIQ — Incentives (ITC) Page
 *
 * - Interactive ITC calculator: capex in → credit out. The math is real
 *   client-side arithmetic on user input; results are labeled as an
 *   illustrative estimate, not tax advice.
 * - The IRS page's stated base rate, shown beside the §48E/45Y conflict. No source is selected.
 *
 * All copy in English. Uses CSS Variables for theming.
 */

import React, { useMemo, useState } from 'react';
import { Landmark } from 'lucide-react';
import { Badge, Card, Input, Switch } from '@energy-intelligence/ui-web';
import GlobalShell from '../components/GlobalShell';
import { illustrativeCredit } from '../lib/policy/itc-credit';
import conflict from '../lib/policy/us-48e-45y-conflict.json';

interface BonusCredit {
  id: string;
  label: string;
  note: string;
}

const BONUS_CREDITS: BonusCredit[] = [
  {
    id: 'domestic-content',
    label: 'Domestic Content Bonus',
    note: 'Qualifying US-manufactured steel, iron and components',
  },
  {
    id: 'energy-community',
    label: 'Energy Community Bonus',
    note: 'Brownfields, coal communities and former fossil sites',
  },
  {
    id: 'low-income',
    label: 'Low-Income Bonus',
    note: 'Facilities serving low-income communities (capacity-limited allocation)',
  },
];

const fmtUSD = (value: number) =>
  value.toLocaleString('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  });

const IncentivesPage: React.FC = () => {
  const [capexRaw, setCapexRaw] = useState('');
  const [rateRaw, setRateRaw] = useState('');
  const [enabled, setEnabled] = useState<Record<string, boolean>>({});
  const estimate = useMemo(() => illustrativeCredit(capexRaw, rateRaw), [capexRaw, rateRaw]);

  return (
    <GlobalShell
      title="Incentives (ITC)"
      breadcrumb={['EnergyIQ', 'Incentives']}
      headerExtra={null}
    >
      <div className="max-w-[1100px] mx-auto space-y-6">
        <div>
          <h2 className="text-[20px] font-bold text-[var(--text-primary)]">
            Federal tax incentives
          </h2>
          <p className="text-[13px] text-[var(--text-secondary)] mt-1">
            Public descriptions of the §48E and §45Y credits disagree. Each source is shown
            with its date. This page does not choose which description controls. It is not
            investment advice and it is not tax advice.
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* ── ITC Calculator ── */}
          <Card
            title={
              <span className="inline-flex items-center gap-2">
                ITC Calculator
                <Badge color="brand">Illustrative estimate</Badge>
              </span>
            }
            padding="lg"
          >
            <div className="space-y-5">
              <div>
                <label
                  htmlFor="itc-capex"
                  className="block text-[12px] font-medium text-[var(--text-secondary)] mb-1.5"
                >
                  Eligible capital expenditure (USD)
                </label>
                <Input
                  id="itc-capex"
                  inputMode="decimal"
                  value={capexRaw}
                  onChange={(e) => setCapexRaw(e.target.value)}
                  placeholder="Type an amount"
                  icon={<span className="text-[13px]">$</span>}
                />
              </div>

              <div>
                <label
                  htmlFor="itc-rate"
                  className="block text-[12px] font-medium text-[var(--text-secondary)] mb-1.5"
                >
                  Rate to illustrate
                </label>
                <Input
                  id="itc-rate"
                  inputMode="decimal"
                  value={rateRaw}
                  onChange={(e) => setRateRaw(e.target.value)}
                  placeholder="Type a decimal"
                />
              </div>

              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="text-[13px] text-[var(--text-primary)]">Base ITC rate</span>
                  <span className="text-[13px] font-mono font-medium text-[var(--text-primary)]">
                    Not selected
                  </span>
                </div>
                {BONUS_CREDITS.map((bonus) => {
                  const switchId = `bonus-${bonus.id}`;
                  const labelId = `${switchId}-label`;
                  return (
                    <div
                      key={bonus.id}
                      className="flex items-start justify-between gap-3 p-2.5 rounded-[var(--radius-md)] border border-[var(--border-default)]"
                    >
                      <div className="min-w-0 flex-1">
                        <div className="text-[13px] font-medium leading-snug text-[var(--text-primary)] break-words">
                          <label id={labelId} htmlFor={switchId} className="cursor-pointer">
                            {bonus.label}
                          </label>
                        </div>
                        <p className="mt-0.5 text-[11px] leading-relaxed text-[var(--text-tertiary)] whitespace-normal break-words">
                          {bonus.note}
                        </p>
                      </div>
                      <Switch
                        id={switchId}
                        aria-labelledby={labelId}
                        data-testid={switchId}
                        checked={!!enabled[bonus.id]}
                        onChange={(checked) =>
                          setEnabled((prev) => ({ ...prev, [bonus.id]: checked }))
                        }
                      />
                    </div>
                  );
                })}
              </div>

              <div className="rounded-[var(--radius-md)] bg-[var(--bg-secondary)] p-4 space-y-2">
                {estimate ? (
                  <>
                    <div className="flex items-center justify-between">
                      <span className="text-[13px] text-[var(--text-secondary)]">Effective ITC rate</span>
                      <span className="text-[15px] font-mono font-semibold text-[var(--text-primary)]">
                        {(estimate.rate * 100).toFixed(0)}%
                      </span>
                    </div>
                    <div className="flex items-center justify-between">
                      <span className="text-[13px] text-[var(--text-secondary)]">
                        Estimated tax credit
                      </span>
                      <span className="text-[20px] font-mono font-bold text-[var(--color-success)]">
                        {fmtUSD(estimate.credit)}
                      </span>
                    </div>
                    <div className="flex items-center justify-between pt-2 border-t border-[var(--border-default)]">
                      <span className="text-[13px] text-[var(--text-secondary)]">
                        Net capex after credit
                      </span>
                      <span className="text-[15px] font-mono font-semibold text-[var(--text-primary)]">
                        {fmtUSD(estimate.net)}
                      </span>
                    </div>
                  </>
                ) : (
                  <p>No rate is selected. No credit is calculated.</p>
                )}
              </div>

              <p className="text-[11px] leading-relaxed text-[var(--text-tertiary)] break-words">
                Illustrative estimate only, computed locally from your inputs. The arithmetic
                does not decide eligibility. Actual credit eligibility depends on prevailing wage
                and apprenticeship rules, placed-in-service timing and IRS guidance. This is not
                investment advice. Consult a tax advisor before making investment decisions.
              </p>
            </div>
          </Card>

          {/* ── Reference column ── */}
          <div className="space-y-6">
            <Card title="As printed on the undated IRS §48E page" padding="lg">
              <ul className="space-y-3">
                {[
                  'That page describes a 30% base rate for projects that meet prevailing wage and apprenticeship requirements, and a 6% base rate when they do not.',
                  'Status: under review. The library record for IRS Notice 2025-42 is awaiting re-verification. This page does not treat the notice, or the 2026-06-06 vacatur report, as settled.',
                  'The calculator does not apply the 6% or 30% description until you type a rate. Typing a rate does not decide which source controls.',
                ].map((line) => (
                  <li
                    key={line.slice(0, 24)}
                    className="flex gap-2.5 text-[13px] leading-relaxed text-[var(--text-secondary)]"
                  >
                    <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--color-brand-500)]" />
                    <span className="min-w-0 break-words">{line}</span>
                  </li>
                ))}
              </ul>
            </Card>

            <Card
              title={
                <span className="inline-flex items-center gap-2">
                  <Landmark size={15} className="text-[var(--color-brand-500)]" />
                  §48E / §45Y — sources side by side
                </span>
              }
              padding="lg"
            >
              <div className="space-y-3" data-testid="us-rules-conflict">
                <p className="text-[13px] leading-relaxed text-[var(--text-secondary)] break-words">
                  {conflict.instruction} {conflict.resolution === null ? 'No source is selected as the one that controls.' : ''}
                </p>
                {conflict.sources.map((source) => (
                  <article
                    key={source.id}
                    className="rounded-[var(--radius-md)] border border-[var(--border-default)] p-3"
                  >
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <h3 className="text-[13px] font-semibold text-[var(--text-primary)]">
                        {source.role}
                      </h3>
                      <span className="text-[11px] text-[var(--text-tertiary)]">{source.date_label}</span>
                    </div>
                    <p className="mt-1 text-[12px] leading-relaxed text-[var(--text-secondary)] break-words">
                      {source.statement}
                    </p>
                    <a
                      className="mt-1 inline-block text-[11px] text-[var(--color-brand-600)] break-all"
                      href={source.url}
                    >
                      {source.publisher}: {source.title}
                    </a>
                  </article>
                ))}
              </div>
            </Card>
          </div>
        </div>
      </div>
    </GlobalShell>
  );
};

export default IncentivesPage;
