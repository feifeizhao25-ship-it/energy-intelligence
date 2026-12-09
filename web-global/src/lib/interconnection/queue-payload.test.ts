import assert from 'node:assert/strict';
import { QUEUE_UNCONNECTED, queueFromPayload } from './queue-payload.ts';

const closed = queueFromPayload({
  connected: false,
  items: [{ project: 'Should not show', position: '12' }],
  note: QUEUE_UNCONNECTED,
});
assert.ok(closed);
assert.equal(closed.connected, false);
assert.deepEqual(closed.rows, []);
assert.equal(closed.note, QUEUE_UNCONNECTED);
assert.equal(/\d/.test(QUEUE_UNCONNECTED), false);

const open = queueFromPayload({
  connected: true,
  items: [{ id: 'q1', project: 'North', position: '4' }],
});
assert.ok(open);
assert.equal(open.connected, true);
assert.equal(open.rows.length, 1);
assert.equal(open.note, null);

assert.equal(queueFromPayload({ items: 'nope' }), null);

console.log('queue-payload ok');
