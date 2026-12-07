'use client';
/**
 * EnergyIQ — International Dashboard Page
 *
 * Distinct information architecture from CN version:
 * - KPI Ribbon: Total Capacity | Avg IRR | Projects | CO₂ Avoided
 * - Left column: Recent Projects + Performance Overview
 * - Right column: Market (PPA/LMP) + Incentive (ITC) + ESG
 *
 * All copy in English. Uses CSS Variables for theming.
 */

import React, { useEffect, useState, useMemo } from 'react';
import Link from 'next/link';
import { Button, Card, Badge, KPIRibbon, Progress } from '@energy-intelligence/ui-web';
import { cn } from '@energy-intelligence/ui-web';
import GlobalShell from '../components/GlobalShell';
import conflict from '../lib/policy/us-48e-45y-conflict.json';
import { trackLandingViewed } from '../lib/analytics';
import { DASHBOARD_KPIS, MARKET_NOT_CONNECTED } from '../lib/market/not-connected';

// ── Types ──────────────────────────────────────────────

interface ProjectItem {
  id: string;
  name: string;
  type: 'PV' | 'Wind' | 'Storage' | 'Hybrid';
  capacityMW: number;
  irr: number;
  status: 'Operating' | 'Construction' | 'Development';
  location: string;
  updated: string;
}

// ── Mock Data ──────────────────────────────────────────

const RECENT_PROJECTS: ProjectItem[] = [];

// ── Sub-components ─────────────────────────────────────

const ProjectTypeDot: React.FC<{ type: ProjectItem['type'] }> = ({ type }) => {
  const colors: Record<ProjectItem['type'], string> = {
    PV: '#F2A93B', Wind: '#4FA8C9', Storage: '#7B5EA8', Hybrid: '#5FAE7A',
  };
  return (
    <span className="inline-flex items-center gap-1.5">
      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: colors[type] }} />
      <span className="text-[13px] font-medium text-[var(--text-primary)]">{type}</span>
    </span>
  );
};

const StatusBadge: React.FC<{ status: ProjectItem['status'] }> = ({ status }) => {
  const map: Record<ProjectItem['status'], { color: 'success' | 'warning' | 'info'; dot?: boolean }> = {
    Operating:   { color: 'success', dot: true },
    Construction:{ color: 'warning', dot: true },
    Development: { color: 'info',    dot: true },
  };
  const cfg = map[status];
  return <Badge color={cfg.color} dot>{status}</Badge>;
};

const MiniLinePlaceholder: React.FC<{ label: string; value: string; trend: string }> = ({ label, value, trend }) => (
  <div className="flex items-center justify-between py-2">
    <div>
      <div className="text-[12px] text-[var(--text-secondary)]">{label}</div>
      <div className="text-[18px] font-semibold font-mono text-[var(--text-primary)]">{value}</div>
    </div>
    <div className="text-[12px] text-[var(--color-success)]">{trend}</div>
  </div>
);

// ── Main Page ──────────────────────────────────────────

const DashboardPage: React.FC = () => {
  const [todayLabel, setTodayLabel] = useState('');

  useEffect(() => {
    trackLandingViewed();
    setTodayLabel(new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }));
  }, []);
  const projectRows = useMemo(() => RECENT_PROJECTS, []);

  return (
    <GlobalShell
      title="Dashboard"
      breadcrumb={['EnergyIQ', 'Dashboard']}
      headerExtra={
        <div className="flex items-center gap-2">
          <Button variant="secondary" size="sm" icon={<span>⬇</span>}>Export</Button>
          <Button variant="primary" size="sm" icon={<span>＋</span>}>New Project</Button>
        </div>
      }
    >
      <div className="max-w-[1400px] mx-auto space-y-6">

        {/* ── Personalized layout (from /api/v1/personalization/daily-layout) ── */}
        {/* ── Header ── */}
        <header className="flex items-start justify-between gap-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-[22px] sm:text-[24px] font-bold text-[var(--text-primary)]">Portfolio Overview</h1>
            </div>
            <p className="text-[13px] text-[var(--text-secondary)] mt-0.5">
              No sample portfolio is shown.{todayLabel ? ` ${todayLabel}` : ''}
            </p>
          </div>
        </header>

        {/* ── KPI Ribbon ── */}
        <KPIRibbon items={[...DASHBOARD_KPIS]} className="grid-cols-2 lg:grid-cols-4" />

        {/* ── Main Grid: 2fr / 1fr ── */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">

          {/* ═══ LEFT COLUMN (2fr) ═══ */}
          <div className="min-w-0 lg:col-span-2 space-y-6">

            {/* ── Recent Projects ── */}
            <Card
              title="Recent Projects"
              extra={
                <Button variant="ghost" size="sm" iconRight={<span>→</span>}>
                  View All
                </Button>
              }
              padding="md"
            >
              <div className="space-y-3">
                {projectRows.map((p) => (
                  <div
                    key={p.id}
                    className="grid min-w-0 grid-cols-2 gap-3 p-3 rounded-[var(--radius-md)] border border-[var(--border-default)] hover:border-[var(--border-strong)] hover:bg-[var(--bg-secondary)] transition-all cursor-pointer sm:flex sm:items-center sm:justify-between"
                  >
                    <div className="min-w-0 sm:flex sm:items-center sm:gap-4">
                      <div className="flex min-w-0 flex-col">
                        <span className="text-[14px] font-medium text-[var(--text-primary)]">{p.name}</span>
                        <span className="text-[12px] text-[var(--text-tertiary)] break-words">{p.location}</span>
                      </div>
                    </div>
                    <div className="grid min-w-0 grid-cols-2 gap-3 sm:flex sm:items-center sm:gap-6">
                      <div className="text-right">
                        <div className="text-[12px] text-[var(--text-tertiary)]">Capacity</div>
                        <div className="text-[14px] font-mono font-medium text-[var(--text-primary)]">{p.capacityMW} MW</div>
                      </div>
                      <div className="text-right">
                        <div className="text-[12px] text-[var(--text-tertiary)]">IRR</div>
                        <div className={cn(
                          'text-[14px] font-mono font-medium',
                          p.irr >= 15 ? 'text-[var(--color-success)]' : 'text-[var(--text-primary)]'
                        )}>
                          {p.irr.toFixed(1)}%
                        </div>
                      </div>
                      <div className="hidden w-20 md:block"><ProjectTypeDot type={p.type} /></div>
                      <div className="col-span-2 min-w-0 sm:w-28"><StatusBadge status={p.status} /></div>
                      <span className="hidden text-[11px] text-[var(--text-tertiary)] w-16 text-right xl:block">{p.updated}</span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            {/* ── Performance Overview ── */}
            <Card title="Performance Overview" padding="lg">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                {/* Monthly Generation */}
                <div>
                  <div className="flex items-center justify-between mb-3">
                    <span className="text-[13px] font-medium text-[var(--text-primary)]">Monthly Generation</span>
                    <Badge color="brand">GWh</Badge>
                  </div>
                  <p className="text-[13px] text-[var(--text-secondary)]">Monthly generation appears after a project is connected.</p>
                </div>
                {/* Key Metrics */}
                <div className="space-y-1">
                  <MiniLinePlaceholder label="Capacity Factor" value="—" trend="Not connected" />
                  <MiniLinePlaceholder label="Availability" value="—" trend="Not connected" />
                  <MiniLinePlaceholder label="Revenue (YTD)" value="—" trend="Not connected" />
                  <MiniLinePlaceholder label="DSCR" value="—" trend="Not connected" />
                  <MiniLinePlaceholder label="LCOE" value="—" trend="Not connected" />
                </div>
              </div>
            </Card>
          </div>

          {/* ═══ RIGHT COLUMN (1fr) ═══ */}
          <div className="col-span-1 space-y-6">

            {/* ── Market Card: PPA + LMP ── */}
            <Card title="Market Prices">
              <p data-testid="market-not-connected" className="text-[13px] leading-relaxed text-[var(--text-secondary)]">
                {MARKET_NOT_CONNECTED}
              </p>
            </Card>

            {/* ── Incentive Tracker: sources, no winner ── */}
            <Card title="Incentive Tracker" padding="md">
              <div className="space-y-3" data-testid="incentive-tracker-conflict">
                <p className="text-[12px] leading-relaxed text-[var(--text-secondary)]">
                  {conflict.instruction}{' '}
                  {conflict.resolution === null ? 'No source is selected.' : ''}{' '}
                  This is not investment advice.
                </p>
                {conflict.sources.map((source) => (
                  <article
                    key={source.id}
                    className="rounded-[var(--radius-md)] border border-[var(--border-default)] p-2.5"
                  >
                    <div className="flex flex-wrap items-baseline justify-between gap-2">
                      <h3 className="text-[12px] font-semibold text-[var(--text-primary)]">
                        {source.role}
                      </h3>
                      <span className="text-[11px] text-[var(--text-tertiary)]">{source.date_label}</span>
                    </div>
                    <p className="mt-1 text-[12px] leading-relaxed text-[var(--text-secondary)]">
                      {source.statement}
                    </p>
                  </article>
                ))}
                <Link
                  href="/incentives"
                  className="inline-block text-[12px] text-[var(--color-brand-600)]"
                >
                  Open the full §48E / §45Y sources
                </Link>
              </div>
            </Card>

            {/* ── ESG Card ── */}
            <Card title="ESG Impact" padding="md">
              <div className="space-y-4">
                {/* CO₂ */}
                <div className="grid grid-cols-2 gap-3">
                  <div className="p-3 rounded-[var(--radius-md)] bg-[var(--bg-secondary)]">
                    <div className="text-[11px] text-[var(--text-tertiary)] mb-1">CO₂ Avoided</div>
                    <div className="text-[20px] font-bold font-mono" style={{ color: '#146c3e' }}>—</div>
                    <div className="text-[11px] text-[var(--text-secondary)]">tons / year</div>
                  </div>
                  <div className="p-3 rounded-[var(--radius-md)] bg-[var(--bg-secondary)]">
                    <div className="text-[11px] text-[var(--text-tertiary)] mb-1">MWh Generated</div>
                    <div className="text-[20px] font-bold font-mono" style={{ color: '#18658f' }}>—</div>
                    <div className="text-[11px] text-[var(--text-secondary)]">GWh YTD</div>
                  </div>
                </div>

                {/* Equivalents */}
                <div className="pt-3 border-t border-[var(--border-default)]">
                  <div className="text-[12px] font-medium text-[var(--text-primary)] mb-2">
                    Equivalent to:
                  </div>
                  <div className="space-y-1.5">
                    <div className="flex items-center gap-2 text-[12px] text-[var(--text-secondary)]">
                      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: '#5FAE7A' }} />
                      269,000 cars taken off the road
                    </div>
                    <div className="flex items-center gap-2 text-[12px] text-[var(--text-secondary)]">
                      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: '#4FA8C9' }} />
                      21.8M trees planted equivalent
                    </div>
                    <div className="flex items-center gap-2 text-[12px] text-[var(--text-secondary)]">
                      <span className="w-1.5 h-1.5 rounded-full" style={{ backgroundColor: '#F2A93B' }} />
                      1.5M households powered
                    </div>
                  </div>
                </div>

                {/* ESG Score */}
                <div className="pt-3 border-t border-[var(--border-default)]">
                  <div className="flex items-center justify-between mb-1">
                    <span className="text-[12px] font-medium text-[var(--text-primary)]">ESG Score</span>
                    <span className="text-[16px] font-bold font-mono" style={{ color: '#146c3e' }}>—</span>
                  </div>
                  <Progress value={0} label="ESG Score" className="w-full" />
                </div>
              </div>
            </Card>

          </div>
        </div>
      </div>
    </GlobalShell>
  );
};

export default DashboardPage;
