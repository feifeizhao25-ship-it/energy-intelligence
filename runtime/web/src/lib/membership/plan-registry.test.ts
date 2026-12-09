import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { registryAmount } from './plan-registry.ts';

const registry = JSON.parse(readFileSync(join(import.meta.dirname, '../entitlements/entitlements.json'), 'utf8'));
assert.equal(registryAmount(registry.tiers.pro, 'yearly_cny'), 1980);
assert.equal(registryAmount(registry.tiers.pro, 'monthly_cny'), 0);
assert.equal(registryAmount(registry.tiers.enterprise, 'yearly_cny'), 33000);
assert.throws(() => registryAmount({}, 'yearly_cny'));

const plans = readFileSync(join(import.meta.dirname, 'plans.ts'), 'utf8');
assert.equal(plans.includes('yearlyPrice: 1980'), false);
assert.equal(plans.includes('price: 5800'), false);
assert.equal(plans.includes('registryAmount('), true);

console.log('plan-registry ok');
