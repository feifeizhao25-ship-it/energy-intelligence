import assert from 'node:assert/strict';
import { POLICY_FEED_UNCONNECTED, policyFeedFromPayload } from './feed-payload.ts';

const closed = policyFeedFromPayload({
  connected: false,
  items: [{ title: 'Should not show', date: '2026-01-01' }],
  note: POLICY_FEED_UNCONNECTED,
});
assert.ok(closed);
assert.equal(closed.connected, false);
assert.deepEqual(closed.rows, []);
assert.equal(closed.note, POLICY_FEED_UNCONNECTED);
assert.equal(/\d/.test(POLICY_FEED_UNCONNECTED), false);

const open = policyFeedFromPayload({ connected: true, items: [{ id: 'p1', title: 'Notice' }] });
assert.ok(open);
assert.equal(open.rows.length, 1);
assert.equal(policyFeedFromPayload([]), null);

console.log('policy-feed ok');
