import { describe, expect, it } from 'vitest';

import { COOKIE_LEGAL_BANNER_ENABLED, LEGAL_CONFIGURED, LEGAL_PAGES } from './unconfigured';

describe('unconfigured legal pages', () => {
  it('keeps policy text off and does not invent a statute or a number', () => {
    expect(LEGAL_CONFIGURED).toBe(false);
    expect(COOKIE_LEGAL_BANNER_ENABLED).toBe(false);
    for (const page of Object.values(LEGAL_PAGES)) {
      expect(page.body).toMatch(/not configured/i);
      expect(page.title + page.body).not.toMatch(/\d/);
      expect(page.title + page.body).not.toMatch(/\p{Script=Han}/u);
    }
  });
});
