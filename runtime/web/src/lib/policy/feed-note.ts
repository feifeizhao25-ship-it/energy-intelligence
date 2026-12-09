export const POLICY_FEED_NOTE = '没有政策动态数据源，不列出新政策。'

export type PolicyFeedView = {
    title: string
    note: string
    items: string[]
}

function asRecord(value: unknown): Record<string, unknown> | null {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return null
    return value as Record<string, unknown>
}

export function policyFeedView(payload: unknown): PolicyFeedView {
    const root = asRecord(payload)
    const data = asRecord(root?.data) ?? root
    if (!data || data.connected !== true) {
        return { title: '未接通', note: POLICY_FEED_NOTE, items: [] }
    }
    const supplied = typeof data.note === 'string' ? data.note : ''
    const note = supplied && !supplied.includes('已审核') && !supplied.includes('已核验')
        ? supplied
        : POLICY_FEED_NOTE
    const items = Array.isArray(data.items)
        ? data.items.flatMap((item) => {
            const row = asRecord(item)
            const title = typeof row?.title === 'string' ? row.title.trim() : ''
            return title ? [title] : []
        })
        : []
    return { title: '已接通', note, items }
}
