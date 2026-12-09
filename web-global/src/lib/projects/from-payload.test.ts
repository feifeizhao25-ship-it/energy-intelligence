import assert from 'node:assert/strict';
import { formatOptionalNumber, projectsFromPayload } from './from-payload.ts';

const rows = projectsFromPayload({
  code: 0,
  data: [{
    id: 'p1',
    name: 'North array',
    technology: 'solar',
    capacity_kw: 2500,
    status: 'draft',
    location: { address: 'Texas', country_code: 'US' },
    updated_at: '2026-03-01T00:00:00Z',
  }],
});

assert.ok(rows);
assert.equal(rows.length, 1);
assert.equal(rows[0].name, 'North array');
assert.equal(rows[0].type, 'PV');
assert.equal(rows[0].capacityMw, 2.5);
assert.equal(rows[0].irr, null);
assert.equal(rows[0].lcoe, null);
assert.equal(rows[0].location, 'Texas');
assert.equal(formatOptionalNumber(null, 1, '%'), 'Not calculated');
assert.equal(formatOptionalNumber(12.5, 1, '%'), '12.5%');
assert.equal(projectsFromPayload({ code: 1, data: [] }), null);
assert.deepEqual(projectsFromPayload({ code: 0, data: [] }), []);

console.log('projects-from-payload ok');
