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
assert.equal(off.title, '关闭')
assert.equal(off.note, SUPPLEMENT_OFF)
assert.equal(JSON.stringify(off).includes('0.95'), false)

assert.equal(supplementStatusView(null).title, '未接通')
assert.equal(supplementStatusView({ automatic: false, written_to_corpus: false, reviewer: '某人' }).title, '未接通')
assert.equal(
    supplementStatusView({ automatic: false, written_to_corpus: false, reviewer: null, note: 'Automatic supplement is off.' }).note,
    SUPPLEMENT_OFF,
)
assert.equal(
    supplementStatusView({ automatic: false, written_to_corpus: false, reviewer: null, note: '已审核通过' }).note,
    SUPPLEMENT_OFF,
)

const page = readFileSync(new URL('../../app/(dashboard)/library/supplement/page.tsx', import.meta.url), 'utf8')
assert.equal(page.includes('已审核'), false)
assert.equal(page.includes('已核验'), false)
console.log('ok')
