import { describe, expect, it } from 'vitest';

import { personalizationPath, resolvePersonaPreview } from './personalization-preview';

describe('signed-in layout is not a sample persona', () => {
  it('uses the signed-in route when no persona is requested', () => {
    expect(resolvePersonaPreview(new URLSearchParams())).toBeNull();
    expect(personalizationPath(null)).toBe('/api/v1/personalization/daily-layout/me');
  });

  it('does not fall back to a named sample when the persona is unknown or domestic', () => {
    expect(resolvePersonaPreview(new URLSearchParams('persona=chen_xin&day=4'))).toBeNull();
    expect(resolvePersonaPreview(new URLSearchParams('persona=unknown&day=99'))).toBeNull();
    expect(personalizationPath(null)).not.toContain('john_smith');
  });

  it('keeps an explicit international sample on the demo route', () => {
    const preview = resolvePersonaPreview(new URLSearchParams('persona=sarah_miller&day=7'));
    expect(preview).toEqual({ persona: 'sarah_miller', day: 7 });
    expect(personalizationPath(preview)).toBe(
      '/api/v1/personalization/daily-layout?persona_id=sarah_miller&day=7',
    );
  });
});
