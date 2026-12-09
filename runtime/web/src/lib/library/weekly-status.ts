export const WEEKLY_UNCONNECTED = '周报对账未接通。不写分数，不写审核人。'
export const WEEKLY_PENDING = '周报候选保持待审核。没有写入分数。没有审核人。'

export type WeeklyView = {
    title: string
    note: string
    sourceCount: number | null
    unresolved: number | null
}

function asRecord(value: unknown): Record<string, unknown> | null {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return null
    return value as Record<string, unknown>
}

function hasHan(text: string): boolean {
    return /[\u3400-\u9fff]/.test(text)
}

export function weeklyStatusView(payload: unknown): WeeklyView {
    const root = asRecord(payload)
    const data = asRecord(root?.data) ?? root
    if (!data || data.written_to_corpus !== false || data.reviewer != null) {
        return { title: '未接通', note: WEEKLY_UNCONNECTED, sourceCount: null, unresolved: null }
    }
    const supplied = typeof data.note === 'string' ? data.note : ''
    const note = supplied && hasHan(supplied) && !supplied.includes('已审核') && !supplied.includes('已核验')
        ? supplied
        : WEEKLY_PENDING
    return {
        title: '待审核',
        note,
        sourceCount: typeof data.source_count === 'number' ? data.source_count : 0,
        unresolved: typeof data.unresolved_conflict_count === 'number' ? data.unresolved_conflict_count : 0,
    }
}
