import { describe, expect, it } from 'vitest';

import { OFFICE_DISCLAIMER, OFFICE_UNAVAILABLE, officeTable } from './office-table';

describe('EnergyIQ office rows', () => {
  it('keeps only the caller rows and does not invent a figure', () => {
    const table = officeTable('Site', [['Capacity', 'caller value']]);
    expect(table).toEqual([['Site'], [OFFICE_DISCLAIMER], ['Capacity', 'caller value']]);
    expect(officeTable('  ', [])).toEqual([['EnergyIQ'], [OFFICE_DISCLAIMER]]);
    const text = `${OFFICE_DISCLAIMER} ${OFFICE_UNAVAILABLE}`;
    expect(text).not.toMatch(/\d/);
    expect(text).not.toMatch(/\p{Script=Han}/u);
    expect(JSON.stringify(table)).not.toContain('IRR');
  });
});
