'use client'

import { useEffect, useState } from 'react'

import { refreshStatusView, type RefreshView } from '@/lib/library/refresh-status'

export default function LibraryRefreshPage() {
    const [view, setView] = useState<RefreshView>(refreshStatusView(null))

    useEffect(() => {
        let live = true
        fetch('/api/v1/library/refresh-status', { credentials: 'include' })
            .then(async (response) => (response.ok ? response.json() : null))
            .then((body) => {
                if (live) setView(refreshStatusView(body))
            })
            .catch(() => {
                if (live) setView(refreshStatusView(null))
            })
        return () => {
            live = false
        }
    }, [])

    return (
        <main className="mx-auto max-w-3xl p-6">
            <h1 className="text-xl font-semibold">资料刷新</h1>
            <p className="mt-3 text-base" data-testid="refresh-status-title">{view.title}</p>
            <p className="mt-2 text-sm leading-6">{view.note}</p>
            {view.total !== null && (
                <p className="mt-2 text-sm leading-6">快照条数 {view.total}。其中待刷新 {view.refreshNeeded}。这些数字不是审核结论。</p>
            )}
        </main>
    )
}
