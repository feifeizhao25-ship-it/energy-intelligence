import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { REPORT_NEEDS_PROJECT, cnReportGenerateBody, cnReportGenerateMessage } from './generate-body.ts'

assert.equal(cnReportGenerateBody({ projectId: ' ', reportType: 'feasibility', format: 'pdf' }), null)
assert.equal(cnReportGenerateMessage({ projectId: '' }), REPORT_NEEDS_PROJECT)
assert.equal(
    cnReportGenerateBody({ projectId: 'p1', reportType: 'market-outlook', format: 'pdf' }),
    null,
)
assert.equal(
    cnReportGenerateBody({ projectId: 'p1', reportType: 'feasibility', format: 'pptx' }),
    null,
)
assert.deepEqual(
    cnReportGenerateBody({ projectId: ' p1 ', reportType: 'investment', format: 'docx' }),
    { project_id: 'p1', report_type: 'investment', format: 'docx' },
)
const body = cnReportGenerateBody({ projectId: 'p1', reportType: 'esg', format: 'pdf' })
assert.equal(JSON.stringify(body).includes('0.4'), false)
assert.equal('price' in (body ?? {}), false)

const page = readFileSync(new URL('../../app/(dashboard)/reports/generate/page.tsx', import.meta.url), 'utf8')
assert.equal(page.includes('pptx'), false)
assert.equal(page.includes('0.4'), false)
console.log('ok')
