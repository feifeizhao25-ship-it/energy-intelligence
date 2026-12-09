import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { PACK_STATIC, marketPackView } from './pack-view.ts'

const view = marketPackView({
  connected: true,
  language: 'en',
  cookie_banner_enabled: false,
  prices_included: false,
  legal_text_included: false,
  note: PACK_STATIC,
  price: 80,
})
assert.equal(view.title, 'Static pack')
assert.equal(view.language, 'English')
assert.equal(view.cookieBanner, 'Off')
assert.equal(JSON.stringify(view).includes('80'), false)

assert.equal(marketPackView(null).title, 'Not connected')
assert.equal(marketPackView({ connected: true, prices_included: true, legal_text_included: false }).title, 'Not connected')

const page = readFileSync(new URL('../../pages/MarketPackPage.tsx', import.meta.url), 'utf8')
assert.equal(/[\u3400-\u9fff]/.test(page), false)
assert.equal(page.toLowerCase().includes('verified'), false)
console.log('ok')
