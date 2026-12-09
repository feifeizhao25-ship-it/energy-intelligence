import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'

import { OPEN_API_NOTE, openApiNote } from './open-api-note.ts'

assert.equal(openApiNote(), OPEN_API_NOTE)
assert.equal(OPEN_API_NOTE.toLowerCase().includes('demo key'), true)
assert.equal(/xny_pk|api\.xinnengyuan|sk_live/i.test(OPEN_API_NOTE), false)

const page = readFileSync(new URL('../../pages/OpenApiPage.tsx', import.meta.url), 'utf8')
assert.equal(/[\u3400-\u9fff]/.test(page), false)
assert.equal(/xny_pk|api\.xinnengyuan|sk_live/i.test(page), false)
assert.equal(page.toLowerCase().includes('verified'), false)
console.log('ok')
