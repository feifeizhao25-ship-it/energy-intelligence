import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { POLICY_FEED_NOTE, policyFeedView } from './feed-note.ts'

const closed = policyFeedView({
    connected: false,
    items: [{ title: '编造的新政策', price: 0.4 }],
})
assert.equal(closed.title, '未接通')
assert.equal(closed.note, POLICY_FEED_NOTE)
assert.deepEqual(closed.items, [])
assert.equal(JSON.stringify(closed).includes('0.4'), false)
assert.equal(JSON.stringify(closed).includes('编造'), false)

assert.equal(policyFeedView(null).title, '未接通')
const open = policyFeedView({ connected: true, items: [{ title: '已有文号' }], note: '已审核通过' })
assert.equal(open.title, '已接通')
assert.equal(open.note, POLICY_FEED_NOTE)
assert.deepEqual(open.items, ['已有文号'])

const page = readFileSync(new URL('../../app/(dashboard)/policies/page.tsx', import.meta.url), 'utf8')
assert.equal(page.includes('policyFeedView'), true)
assert.equal(page.includes('0.4'), false)
console.log('ok')
