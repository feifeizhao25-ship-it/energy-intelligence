import assert from 'node:assert/strict';
import { PRICE_ALERT_NOTE, alertsFromPayload } from './from-payload.ts';

const view = alertsFromPayload({
  policy: {
    subscriptions: [{ id: 's1', province: 'Texas', topic: 'tax credit', created_at: '2026-01-02' }],
    rules: [{ id: 'r1', name: 'Queue change', enabled: true, last_triggered_at: null }],
  },
  project: {
    alerts: [{ id: 'a1', project_id: 'p', severity: 'high', message: 'Inverter offline', acknowledged_at: null }],
  },
  price: { available: false, reason: '没有电价提醒数据源，不生成价格告警' },
});

assert.ok(view);
assert.equal(view.priceNote, PRICE_ALERT_NOTE);
assert.equal(view.priceNote.includes('没有'), false);
assert.equal(/\d/.test(view.priceNote), false);
assert.deepEqual(view.rows.map((row) => row.id), ['a1', 's1', 'r1']);
assert.equal(view.rows[0].severity, 'high');
assert.equal(view.rows[0].title, 'Inverter offline');

const empty = alertsFromPayload({ policy: { subscriptions: [], rules: [] }, project: { alerts: [] }, price: { available: false } });
assert.ok(empty);
assert.deepEqual(empty.rows, []);
assert.equal(empty.priceNote, PRICE_ALERT_NOTE);

assert.equal(alertsFromPayload({ items: [] }), null);
assert.equal(alertsFromPayload(null), null);

console.log('alerts-from-payload ok');
