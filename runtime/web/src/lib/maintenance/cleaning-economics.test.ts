import assert from 'node:assert/strict';
import { CLEANING_UNDECIDED, cleaningEconomics } from './cleaning-economics.ts';

const missing = cleaningEconomics({ dailyGenerationKwh: 1000, pricePerKwh: 0.4, cleaningCost: 800 });
assert.equal(missing.ok, false);
if (!missing.ok) assert.equal(missing.reason, CLEANING_UNDECIDED);
assert.equal(CLEANING_UNDECIDED.includes('0.15'), false);
assert.equal(CLEANING_UNDECIDED.includes('4'), false);

const priced = cleaningEconomics({
    soilingFractionPerDay: 0.01,
    dailyGenerationKwh: 1000,
    pricePerKwh: 0.5,
    cleaningCost: 100,
});
assert.equal(priced.ok, true);
if (priced.ok) {
    assert.equal(priced.dailyLossKwh, 10);
    assert.equal(priced.dailyRevenueLoss, 5);
    assert.equal(priced.paybackDays, 20);
}

console.log('cleaning-economics ok');
