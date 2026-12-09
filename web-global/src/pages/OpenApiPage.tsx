'use client'

import GlobalShell from '../components/GlobalShell'
import { openApiNote } from '../lib/developer/open-api-note'

export default function OpenApiPage() {
  return (
    <GlobalShell title="Open API" breadcrumb={['EnergyIQ', 'Open API']}>
      <h2 className="text-[20px] font-bold text-[var(--text-primary)]">Open API</h2>
      <p className="mt-3 text-[14px] leading-6" data-testid="open-api-note">{openApiNote()}</p>
    </GlobalShell>
  )
}
