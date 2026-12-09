import assert from 'node:assert/strict';
import { policySearchPath, uncheckedFreshnessRows } from './policy-search-path.ts';

const unset = policySearchPath('电价', '');
assert.equal(unset, `/api/policies?q=${encodeURIComponent('电价')}`);
assert.equal(unset.includes('asOf'), false);

const dated = policySearchPath('a b', '2025-12-31');
assert.equal(dated, '/api/policies?q=a%20b&asOf=2025-12-31');

const rows = uncheckedFreshnessRows();
assert.deepEqual(rows.map((row) => row.name), ['电价', '政策', '因子']);
for (const row of rows) {
    assert.equal(row.status, '未检查');
    assert.equal(row.asOf, '');
    assert.equal(/\d/.test(`${row.status}${row.asOf}`), false);
    assert.equal(row.status.includes('达标'), false);
}

console.log('policy-search-path ok');
