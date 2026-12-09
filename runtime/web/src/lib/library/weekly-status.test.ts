import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { WEEKLY_PENDING, weeklyStatusView } from './weekly-status.ts'

const pending = weeklyStatusView({
    written_to_corpus: false,
    reviewer: null,
    source_count: 12,
    unresolved_conflict_count: 1,
    note: WEEKLY_PENDING,
    excerpt: '全国因子 0.5306',
})
assert.equal(pending.title, '待审核')
assert.equal(pending.sourceCount, 12)
assert.equal(pending.unresolved, 1)
assert.equal(JSON.stringify(pending).includes('0.5306'), false)

assert.equal(weeklyStatusView(null).title, '未接通')
assert.equal(weeklyStatusView({ written_to_corpus: false, reviewer: '某人' }).title, '未接通')
assert.equal(
    weeklyStatusView({ written_to_corpus: false, reviewer: null, note: 'Weekly candidates stay pending review.' }).note,
    WEEKLY_PENDING,
)
assert.equal(
    weeklyStatusView({ written_to_corpus: false, reviewer: null, note: '已审核通过' }).note,
    WEEKLY_PENDING,
)

const page = readFileSync(new URL('../../app/(dashboard)/library/weekly/page.tsx', import.meta.url), 'utf8')
assert.equal(page.includes('已审核'), false)
assert.equal(page.includes('已核验'), false)
assert.equal(page.includes('0.5306'), false)
console.log('ok')
