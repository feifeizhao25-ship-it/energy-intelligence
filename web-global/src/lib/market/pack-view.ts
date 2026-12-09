export const PACK_UNCONNECTED = 'No market pack is connected. No price and no legal text are listed.'
export const PACK_STATIC =
  'The market pack is a static English file. It lists no price and no legal text. The cookie banner stays off unless the pack and the operator both enable it.'

export type PackView = {
  title: string
  note: string
  language: string | null
  cookieBanner: string
}

function asRecord(value: unknown): Record<string, unknown> | null {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return null
  return value as Record<string, unknown>
}

function hasHan(text: string): boolean {
  return /[\u3400-\u9fff]/.test(text)
}

export function marketPackView(payload: unknown): PackView {
  const data = asRecord(payload)
  if (!data || data.connected !== true || data.prices_included !== false || data.legal_text_included !== false) {
    return { title: 'Not connected', note: PACK_UNCONNECTED, language: null, cookieBanner: 'Off' }
  }
  const supplied = typeof data.note === 'string' ? data.note : ''
  const note = supplied && !hasHan(supplied) && !/verified/i.test(supplied) ? supplied : PACK_STATIC
  return {
    title: 'Static pack',
    note,
    language: data.language === 'en' ? 'English' : null,
    cookieBanner: data.cookie_banner_enabled === true ? 'Enabled by the pack' : 'Off',
  }
}
