import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { SUPPLEMENT_OFF, supplementStatusView } from './supplement-status.ts'

const off = supplementStatusView({
  automatic: false,
  written_to_corpus: false,
  reviewer: null,
  note: SUPPLEMENT_OFF,
  score: 0.95,
})
assert.equal(off.title, 'Off')
assert.equal(off.note, SUPPLEMENT_OFF)
assert.equal(JSON.stringify(off).includes('0.95'), false)

assert.equal(supplementStatusView(null).title, 'Not connected')
assert.equal(supplementStatusView({ automatic: false, written_to_corpus: false, reviewer: 'someone' }).title, 'Not connected')
assert.equal(
  supplementStatusView({ automatic: false, written_to_corpus: false, reviewer: null, note: '自动补充保持关闭' }).note,
  SUPPLEMENT_OFF,
)

const page = readFileSync(new URL('../../pages/SupplementStatusPage.tsx', import.meta.url), 'utf8')
assert.equal(/[\u3400-\u9fff]/.test(page), false)
assert.equal(page.toLowerCase().includes('verified'), false)
console.log('ok')
