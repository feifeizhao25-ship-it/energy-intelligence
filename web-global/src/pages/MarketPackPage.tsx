'use client'

import { useEffect, useState } from 'react'

import GlobalShell from '../components/GlobalShell'
import { marketPackView, type PackView } from '../lib/market/pack-view'

export default function MarketPackPage() {
  const [view, setView] = useState<PackView>(marketPackView(null))

  useEffect(() => {
    let live = true
    fetch('/api/v1/market-pack', { credentials: 'include' })
      .then(async (response) => (response.ok ? response.json() : null))
      .then((body) => {
        if (live) setView(marketPackView(body))
      })
      .catch(() => {
        if (live) setView(marketPackView(null))
      })
    return () => {
      live = false
    }
  }, [])

  return (
    <GlobalShell title="Market pack" breadcrumb={['EnergyIQ', 'Market pack']}>
      <h2 className="text-[20px] font-bold text-[var(--text-primary)]">Market pack</h2>
      <p className="mt-3 text-[14px]" data-testid="market-pack-title">{view.title}</p>
      <p className="mt-2 text-[13px] leading-6 text-[var(--text-secondary)]">{view.note}</p>
      {view.language && (
        <p className="mt-2 text-[13px] leading-6 text-[var(--text-secondary)]">Language: {view.language}. Cookie banner: {view.cookieBanner}.</p>
      )}
    </GlobalShell>
  )
}
