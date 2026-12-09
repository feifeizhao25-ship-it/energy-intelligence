'use client'

import { useEffect, useState } from 'react'

import { supplementStatusView, type SupplementView } from '@/lib/library/supplement-status'

export default function LibrarySupplementPage() {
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
        <main className="mx-auto max-w-3xl p-6">
            <h1 className="text-xl font-semibold">自动补充</h1>
            <p className="mt-3 text-base" data-testid="supplement-status-title">{view.title}</p>
            <p className="mt-2 text-sm leading-6">{view.note}</p>
        </main>
    )
}
