import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { FILING_UNCONFIGURED, filingRecordLabel } from './filing-record.ts'

assert.equal(filingRecordLabel(undefined), FILING_UNCONFIGURED)
assert.equal(filingRecordLabel('  '), FILING_UNCONFIGURED)
assert.equal(filingRecordLabel('京ICP备00000000号'), '备案号：京ICP备00000000号')
assert.equal(FILING_UNCONFIGURED.includes('京ICP'), false)

const page = readFileSync(new URL('../../app/privacy/page.tsx', import.meta.url), 'utf8')
assert.equal(page.includes('filingRecordLabel'), true)
assert.equal(page.includes('京ICP'), false)
console.log('ok')
