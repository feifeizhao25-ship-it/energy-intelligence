'use client'

import { useEffect, useState } from 'react'

import { weeklyStatusView, type WeeklyView } from '@/lib/library/weekly-status'

export default function LibraryWeeklyPage() {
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
        <main className="mx-auto max-w-3xl p-6">
            <h1 className="text-xl font-semibold">周报对账</h1>
            <p className="mt-3 text-base" data-testid="weekly-status-title">{view.title}</p>
            <p className="mt-2 text-sm leading-6">{view.note}</p>
            {view.sourceCount !== null && (
                <p className="mt-2 text-sm leading-6">候选 {view.sourceCount} 条。未决冲突 {view.unresolved} 条。这些数字不是分数，也不是电价。</p>
            )}
        </main>
    )
}
