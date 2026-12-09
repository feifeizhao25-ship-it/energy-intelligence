export const WEEKLY_UNCONNECTED =
  'Weekly reconciliation is not connected. No score is written. No reviewer is recorded.'
export const WEEKLY_PENDING =
  'Weekly candidates stay pending review. No score is written. No reviewer is recorded.'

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
    return { title: 'Not connected', note: WEEKLY_UNCONNECTED, sourceCount: null, unresolved: null }
  }
  const supplied = typeof data.note === 'string' ? data.note : ''
  const note = supplied && !hasHan(supplied) && !/verified/i.test(supplied) ? supplied : WEEKLY_PENDING
  return {
    title: 'Pending review',
    note,
    sourceCount: typeof data.source_count === 'number' ? data.source_count : 0,
    unresolved: typeof data.unresolved_conflict_count === 'number' ? data.unresolved_conflict_count : 0,
  }
}
