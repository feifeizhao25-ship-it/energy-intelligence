'use client'

import { useEffect, useState } from 'react'

import GlobalShell from '../components/GlobalShell'
import { supplementStatusView, type SupplementView } from '../lib/library/supplement-status'

export default function SupplementStatusPage() {
  const [view, setView] = useState<SupplementView>(supplementStatusView(null))

  useEffect(() => {
    let live = true
    fetch('/api/v1/library/supplement-status', { credentials: 'include' })
      .then(async (response) => (response.ok ? response.json() : null))
      .then((body) => {
        if (live) setView(supplementStatusView(body))
      })
      .catch(() => {
        if (live) setView(supplementStatusView(null))
      })
    return () => {
      live = false
    }
  }, [])

  return (
    <GlobalShell title="Automatic supplement" breadcrumb={['EnergyIQ', 'Automatic supplement']}>
      <h2 className="text-[20px] font-bold text-[var(--text-primary)]">Automatic supplement</h2>
      <p className="mt-3 text-[14px]" data-testid="supplement-status-title">{view.title}</p>
      <p className="mt-2 text-[13px] leading-6 text-[var(--text-secondary)]">{view.note}</p>
    </GlobalShell>
  )
}
