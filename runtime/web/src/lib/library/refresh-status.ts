export const REFRESH_UNCONNECTED = '资料刷新状态未接通。不显示审核人。'
export const REFRESH_PENDING = '快照保持待审核。没有写入知识库。没有审核人。'

export type RefreshView = {
    title: string
    note: string
    total: number | null
    refreshNeeded: number | null
}

function asRecord(value: unknown): Record<string, unknown> | null {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return null
    return value as Record<string, unknown>
}

export function refreshStatusView(payload: unknown): RefreshView {
    const root = asRecord(payload)
    const data = asRecord(root?.data) ?? root
    if (!data || data.written_to_corpus !== false || data.reviewer != null) {
        return { title: '未接通', note: REFRESH_UNCONNECTED, total: null, refreshNeeded: null }
    }
    const supplied = typeof data.note === 'string' ? data.note : ''
    const note = supplied && !supplied.includes('已审核') && !supplied.includes('已核验')
        ? supplied
        : REFRESH_PENDING
    return {
        title: '待审核',
        note,
        total: typeof data.total === 'number' ? data.total : 0,
        refreshNeeded: typeof data.refresh_needed_count === 'number' ? data.refresh_needed_count : 0,
    }
}
