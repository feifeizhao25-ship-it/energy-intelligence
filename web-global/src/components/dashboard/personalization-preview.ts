const SAMPLE_PERSONAS = new Set(['john_smith', 'sarah_miller']);

export interface PersonaPreview {
  persona: string;
  day: number;
}

/** A sample persona is shown only when the URL asks for one. Otherwise the signed-in layout is used. */
export function resolvePersonaPreview(
  searchParams: Pick<URLSearchParams, 'get'> | null,
): PersonaPreview | null {
  const requested = searchParams?.get('persona')?.trim() ?? '';
  if (!SAMPLE_PERSONAS.has(requested)) return null;
  const parsed = parseInt(searchParams?.get('day') || '', 10);
  const day = parsed >= 1 && parsed <= 7 ? parsed : 1;
  return { persona: requested, day };
}

export function personalizationPath(preview: PersonaPreview | null): string {
  if (!preview) return '/api/v1/personalization/daily-layout/me';
  return `/api/v1/personalization/daily-layout?persona_id=${encodeURIComponent(preview.persona)}&day=${preview.day}`;
}
