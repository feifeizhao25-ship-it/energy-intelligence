import { describe, expect, it } from 'vitest';
import { ROLE_HOME_EMPTY, roleHome } from './role-home';

describe('role home', () => {
  it('does not assume a role or a sample person when preferences are empty', () => {
    for (const role of [null, undefined, '', 'john_smith', 'chen_xin']) {
      const home = roleHome(role);
      expect(home.note).toBe(ROLE_HOME_EMPTY);
      expect(home.modules.join(' ')).not.toMatch(/john|chen|smith/i);
    }
  });

  it('orders modules differently for each saved role', () => {
    const investor = roleHome('investor').modules.join(',');
    const operations = roleHome('operations').modules.join(',');
    const developer = roleHome('developer').modules.join(',');
    const analyst = roleHome('analyst').modules.join(',');
    expect(new Set([investor, operations, developer, analyst]).size).toBe(4);
    expect(roleHome('investor').note).toContain('investor');
    expect(roleHome('operations').modules[0]).toBe('Plant health');
  });
});
