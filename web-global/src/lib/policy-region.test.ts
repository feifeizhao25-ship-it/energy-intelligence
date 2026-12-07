import { describe, expect, it } from 'vitest';
import { policiesForRegion, policyRegionOptions } from './policy-region';

describe('policy region filter', () => {
  it('keeps only the selected jurisdiction and does not invent missing ones', () => {
    const rows = [{ title: 'Federal', jurisdiction: 'Federal' }, { title: 'Texas', region: 'Texas' }, { title: 'Bare' }];
    expect(policiesForRegion(rows, 'Texas').map((row) => row.title)).toEqual(['Texas']);
    expect(policiesForRegion(rows, 'All')).toHaveLength(3);
    expect(policyRegionOptions(rows)).toEqual(['Federal', 'Texas']);
  });
});
