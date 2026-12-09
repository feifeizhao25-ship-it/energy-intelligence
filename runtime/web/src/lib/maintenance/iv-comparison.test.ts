import assert from 'node:assert/strict';
import { IV_NEEDS_NAMEPLATE, ivComparison } from './iv-comparison.ts';

const full = {
    voc_nom: 40, isc_nom: 10, vmp_nom: 32, imp_nom: 9, pmax_nom: 288,
    voc_meas: 38, isc_meas: 10, vmp_meas: 30, imp_meas: 9, pmax_meas: 270,
    irradiance: 800, temperature: 30,
};

assert.equal(ivComparison({ ...full, voc_nom: undefined }).ok, false);
assert.equal(ivComparison(full).ok, true);
const compared = ivComparison(full);
if (compared.ok) {
    assert.equal(compared.rows[0].deviation, (38 - 40) / 40);
    assert.equal(compared.irradiance, 800);
    assert.equal(compared.temperature, 30);
}
assert.equal(IV_NEEDS_NAMEPLATE.includes('0.95'), false);
assert.equal(ivComparison({ ...full, irradiance: 1000, temperature: undefined }).ok, false);

console.log('iv-comparison ok');
