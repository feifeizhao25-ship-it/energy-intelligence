import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

const banned = /xny_pk_demo|api\.xinnengyuan\.ai|monitoring|calculate\/solar/
const files = [
    new URL('page.tsx', import.meta.url),
    new URL('../../../../docs/OPEN_API.md', import.meta.url),
    new URL('../../../../docs/DEVELOPER_PLATFORM.md', import.meta.url),
]
for (const file of files) {
    const text = readFileSync(file, 'utf8')
    assert.equal(banned.test(text), false, String(file))
}
const page = readFileSync(files[0], 'utf8')
assert.equal(page.includes('/api/v1/projects'), true)
assert.equal(page.includes('演示密钥'), true)
console.log('ok')
