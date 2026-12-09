'use client';
/**
 * EnergyIQ — Alerts Page
 *
 * Operational and market alerts fed by GET /api/v1/alerts. When the API is
 * not configured or unreachable, an honest empty state is shown.
 *
 * All copy in English. Uses CSS Variables for theming.
 */

import React from 'react';
import { Bell } from 'lucide-react';
import { Badge, Card } from '@energy-intelligence/ui-web';
import GlobalShell from '../components/GlobalShell';
import EmptyState from '../components/EmptyState';
import { useAlertFeed } from '../hooks/useAlertFeed';
import { serviceNotice } from '../lib/service-notice';

function severityBadge(value: unknown): {
  label: string;
  color: 'danger' | 'warning' | 'info' | 'neutral';
} {
  const text = String(value ?? '').toLowerCase();
  if (text === 'critical' || text === 'high') return { label: 'Critical', color: 'danger' };
  if (text === 'warning' || text === 'medium') return { label: 'Warning', color: 'warning' };
  if (text === 'info' || text === 'low') return { label: 'Info', color: 'info' };
  return { label: value ? String(value) : 'Notice', color: 'neutral' };
}

const AlertsPage: React.FC = () => {
  const { state, failure, rows, priceNote, reload } = useAlertFeed();
  const notice = serviceNotice(failure ?? 'offline', 'alerts');

  return (
    <GlobalShell title="Alerts" breadcrumb={['EnergyIQ', 'Alerts']}>
      <div className="max-w-[1100px] mx-auto space-y-6">
        <div>
          <h2 className="text-[20px] font-bold text-[var(--text-primary)]">Alerts</h2>
          <p className="text-[13px] text-[var(--text-secondary)] mt-1">
            Project alarms and policy subscriptions already saved for this account. Price alerts are listed only when a price source is connected.
          </p>
        </div>
        {state === 'ready' && priceNote ? (
          <Card padding="md">
            <p className="text-[13px] text-[var(--text-secondary)]">{priceNote}</p>
          </Card>
        ) : null}

        {state === 'loading' ? (
          <Card padding="lg">
            <div className="py-10 text-center" role="status">
              <p className="text-[13px] text-[var(--text-primary)]">Loading alerts from the alerts service.</p>
              <p className="mt-1 text-[12px] text-[var(--text-secondary)]">Wait a few seconds. If the service does not answer, the next card says so and offers Retry.</p>
            </div>
          </Card>
        ) : state === 'unavailable' ? (
          <EmptyState
            icon={<Bell size={22} />}
            title={notice.title}
            description={notice.description}
            actionLabel="Retry"
            onAction={reload}
          />
        ) : rows.length === 0 ? (
          <EmptyState
            icon={<Bell size={22} />}
            title="No active alerts"
            description="Nothing needs your attention right now. New alerts will appear here as they are raised."
            actionLabel="Refresh"
            onAction={reload}
          />
        ) : (
          <div className="space-y-3">
            {rows.map((row, i) => {
              const severity = severityBadge(row.severity);
              return (
                <Card key={String(row.id ?? i)} padding="md">
                  <div className="flex items-start justify-between gap-4">
                    <div className="min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <Badge color={severity.color} dot>
                          {severity.label}
                        </Badge>
                        <span className="text-[14px] font-semibold text-[var(--text-primary)]">
                          {String(row.title ?? row.name ?? 'Alert')}
                        </span>
                      </div>
                      {!!(row.message ?? row.description) && (
                        <p className="mt-1.5 text-[13px] leading-relaxed text-[var(--text-secondary)]">
                          {String(row.message ?? row.description)}
                        </p>
                      )}
                    </div>
                    {!!(row.created_at ?? row.time ?? row.timestamp) && (
                      <span className="shrink-0 text-[11px] text-[var(--text-tertiary)]">
                        {String(row.created_at ?? row.time ?? row.timestamp)}
                      </span>
                    )}
                  </div>
                </Card>
              );
            })}
          </div>
        )}
      </div>
    </GlobalShell>
  );
};

export default AlertsPage;
