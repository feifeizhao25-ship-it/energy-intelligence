import { describe, expect, it } from 'vitest';

import { illustrativeCredit } from './itc-credit';

describe('illustrative ITC credit', () => {
  it('does not calculate until both a capex and a typed rate are present', () => {
    expect(illustrativeCredit('', '')).toBeNull();
    expect(illustrativeCredit('2000000', '')).toBeNull();
    expect(illustrativeCredit('2000000', '0.3')).toEqual({
      rate: 0.3,
      credit: 600000,
      net: 1400000,
    });
  });
});
