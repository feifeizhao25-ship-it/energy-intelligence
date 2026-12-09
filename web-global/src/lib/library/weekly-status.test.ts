import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { WEEKLY_PENDING, weeklyStatusView } from './weekly-status.ts'

const pending = weeklyStatusView({
  written_to_corpus: false,
  reviewer: null,
  source_count: 12,
  unresolved_conflict_count: 1,
  note: WEEKLY_PENDING,
  excerpt: 'factor 0.5306 kgCO2/kWh',
})
assert.equal(pending.title, 'Pending review')
assert.equal(pending.sourceCount, 12)
assert.equal(pending.unresolved, 1)
assert.equal(JSON.stringify(pending).includes('0.5306'), false)
assert.equal(JSON.stringify(pending).includes('excerpt'), false)

assert.equal(weeklyStatusView(null).title, 'Not connected')
assert.equal(weeklyStatusView({ written_to_corpus: false, reviewer: 'someone' }).title, 'Not connected')
assert.equal(
  weeklyStatusView({ written_to_corpus: false, reviewer: null, note: '周报候选保持待审核' }).note,
  WEEKLY_PENDING,
)

const page = readFileSync(new URL('../../pages/WeeklyStatusPage.tsx', import.meta.url), 'utf8')
assert.equal(/[\u3400-\u9fff]/.test(page), false)
assert.equal(page.includes('verified'), false)
console.log('ok')
