import assert from 'node:assert/strict';
import { DOWNTIME_MISSING, downtimeLoss } from './downtime-loss.ts';

const missing = downtimeLoss({ capacityKw: 10, hours: 4 });
assert.equal(missing.ok, false);
if (!missing.ok) assert.equal(missing.reason, DOWNTIME_MISSING);

const priced = downtimeLoss({ capacityKw: 10, hours: 4, capacityFactor: 0.2, pricePerKwh: 0.5 });
assert.equal(priced.ok, true);
if (priced.ok) {
  assert.equal(priced.kwh, 8);
  assert.equal(priced.lossYuan, 4);
}

assert.equal(downtimeLoss({ capacityKw: 10, hours: 4, capacityFactor: 1.2, pricePerKwh: 0.5 }).ok, false);
assert.equal(DOWNTIME_MISSING.includes('0.35'), false);
assert.equal(DOWNTIME_MISSING.includes('4.5'), false);

console.log('downtime-loss ok');
