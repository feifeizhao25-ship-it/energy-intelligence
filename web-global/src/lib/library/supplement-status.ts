export const SUPPLEMENT_UNCONNECTED =
  'Automatic supplement status is not connected. Nothing is listed as written.'
export const SUPPLEMENT_OFF =
  'Automatic supplement is off. Nothing was written into the knowledge base. No reviewer is recorded.'

export type SupplementView = {
  title: string
  note: string
}

function asRecord(value: unknown): Record<string, unknown> | null {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null
  return value as Record<string, unknown>
}

function hasHan(text: string): boolean {
  return /[\u3400-\u9fff]/.test(text)
}

export function supplementStatusView(payload: unknown): SupplementView {
  const root = asRecord(payload)
  const data = asRecord(root?.data) ?? root
  if (!data || data.automatic !== false || data.written_to_corpus !== false || data.reviewer != null) {
    return { title: 'Not connected', note: SUPPLEMENT_UNCONNECTED }
  }
  const supplied = typeof data.note === 'string' ? data.note : ''
  const note = supplied && !hasHan(supplied) && !/verified/i.test(supplied) ? supplied : SUPPLEMENT_OFF
  return { title: 'Off', note }
}
