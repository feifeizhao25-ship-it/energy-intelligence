'use client'

import { useEffect, useState } from 'react'

import GlobalShell from '../components/GlobalShell'
import { weeklyStatusView, type WeeklyView } from '../lib/library/weekly-status'

export default function WeeklyStatusPage() {
  const [view, setView] = useState<WeeklyView>(weeklyStatusView(null))

  useEffect(() => {
    let live = true
    fetch('/api/v1/library/weekly-status', { credentials: 'include' })
      .then(async (response) => (response.ok ? response.json() : null))
      .then((body) => {
        if (live) setView(weeklyStatusView(body))
      })
      .catch(() => {
        if (live) setView(weeklyStatusView(null))
      })
    return () => {
      live = false
    }
  }, [])

  return (
    <GlobalShell title="Weekly reconciliation" breadcrumb={['EnergyIQ', 'Weekly reconciliation']}>
      <h2 className="text-[20px] font-bold text-[var(--text-primary)]">Weekly reconciliation</h2>
      <p className="mt-3 text-[14px]" data-testid="weekly-status-title">{view.title}</p>
      <p className="mt-2 text-[13px] leading-6 text-[var(--text-secondary)]">{view.note}</p>
      {view.sourceCount !== null && (
        <p className="mt-2 text-[13px] leading-6 text-[var(--text-secondary)]">
          {view.sourceCount} candidates. {view.unresolved} conflicts have no resolution. These counts are not a score.
        </p>
      )}
    </GlobalShell>
  )
}
