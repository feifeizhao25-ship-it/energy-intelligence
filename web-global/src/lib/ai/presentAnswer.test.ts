import { describe, expect, it } from 'vitest';
import { BOTTOM_LINE_NOTICE, presentAnswer } from './presentAnswer';

describe('presentAnswer', () => {
  it('replaces a recommendation before it is shown', () => {
    expect(presentAnswer('I recommend investing in this plant.')).toBe(BOTTOM_LINE_NOTICE);
    expect(presentAnswer('This site is worth investing.')).toBe(BOTTOM_LINE_NOTICE);
    expect(presentAnswer('Guaranteed returns if you finance it now.')).toBe(BOTTOM_LINE_NOTICE);
    expect(presentAnswer('You should buy the offtake.')).toBe(BOTTOM_LINE_NOTICE);
  });

  it('keeps the notice and an ordinary explanation', () => {
    expect(presentAnswer(BOTTOM_LINE_NOTICE)).toBe(BOTTOM_LINE_NOTICE);
    expect(presentAnswer('Not investment advice. The tariff is the contract price.')).toContain('Not investment advice');
    expect(presentAnswer('Capacity factor is annual energy divided by rated energy.')).toContain('Capacity factor');
  });
});
