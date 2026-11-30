import { describe, expect, it } from 'vitest';

import { COOKIE_CHOICE_KEY, readCookieChoice, writeCookieChoice } from './cookieChoice';

function memory() {
  const data = new Map<string, string>();
  return {
    getItem: (key: string) => data.get(key) ?? null,
    setItem: (key: string, value: string) => {
      data.set(key, value);
    },
  };
}

describe('cookie choice', () => {
  it('stays undecided until the person picks, and optional is not the default', () => {
    const storage = memory();
    expect(readCookieChoice(storage)).toBeNull();
    writeCookieChoice(storage, 'necessary');
    expect(storage.getItem(COOKIE_CHOICE_KEY)).toBe('necessary');
    expect(readCookieChoice(storage)).toBe('necessary');
    writeCookieChoice(storage, 'optional');
    expect(readCookieChoice(storage)).toBe('optional');
  });
});
