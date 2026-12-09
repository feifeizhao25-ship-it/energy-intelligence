import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { PRICE_ALERT_NOTE, alertPageSections } from './page-sections.ts'

const sections = alertPageSections({
    data: {
        notices: [{ id: 'n1', title: '文号更新', body: '一条已订阅的政策。' }],
        project: { alerts: [] },
        price: { available: false, reason: '隐藏', items: [{ amount: 0.4 }] },
    },
})
assert.equal(sections.notices.length, 1)
assert.equal(sections.projectNote, '本页没有项目告警。')
assert.equal(sections.priceNote, PRICE_ALERT_NOTE)
assert.equal(JSON.stringify(sections).includes('0.4'), false)
assert.equal(JSON.stringify(sections).includes('隐藏'), false)

const withProject = alertPageSections({
    project: { alerts: [{ id: 'a1', message: '逆变器停机' }] },
})
assert.equal(withProject.projectAlerts[0].title, '逆变器停机')
assert.equal(withProject.projectNote, '')

const page = readFileSync(new URL('../../app/(dashboard)/alerts/page.tsx', import.meta.url), 'utf8')
assert.equal(page.includes('priceNote'), true)
assert.equal(page.includes('0.4'), false)
console.log('ok')
