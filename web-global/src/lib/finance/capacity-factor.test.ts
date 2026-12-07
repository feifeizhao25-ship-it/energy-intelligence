import { describe, expect, it } from 'vitest';
import { capacityFactorFraction } from './capacity-factor';

describe('capacity factor', () => {
  it('turns a percent into the fraction the finance API accepts', () => {
    expect(capacityFactorFraction(24)).toBeCloseTo(0.24);
    expect(capacityFactorFraction(0.24)).toBeCloseTo(0.24);
  });
});
