import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { REFRESH_PENDING, refreshStatusView } from './refresh-status.ts'

const pending = refreshStatusView({
    written_to_corpus: false,
    reviewer: null,
    total: 4,
    refresh_needed_count: 1,
    note: REFRESH_PENDING,
})
assert.equal(pending.title, '待审核')
assert.equal(pending.note, REFRESH_PENDING)
assert.equal(pending.total, 4)
assert.equal(pending.refreshNeeded, 1)

const wrapped = refreshStatusView({
    data: { written_to_corpus: false, reviewer: null, total: 2, refresh_needed_count: 0, note: REFRESH_PENDING },
})
assert.equal(wrapped.title, '待审核')
assert.equal(wrapped.total, 2)

assert.equal(refreshStatusView(null).title, '未接通')
assert.equal(refreshStatusView({ written_to_corpus: false, reviewer: '某人' }).title, '未接通')
assert.equal(refreshStatusView({ written_to_corpus: false, reviewer: null, note: '已审核' }).note, REFRESH_PENDING)
assert.equal(refreshStatusView(null).note.includes('审核人'), true)

const page = readFileSync(new URL('../../app/(dashboard)/library/refresh/page.tsx', import.meta.url), 'utf8')
assert.equal(page.includes('已审核'), false)
assert.equal(page.includes('已核验'), false)
console.log('ok')
