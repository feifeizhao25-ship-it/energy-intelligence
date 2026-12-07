export type BackendResource = {
  ghi: number | null;
  score: number | null;
  meanSpeed: number | null;
  grade: string | null;
};

function numOf(json: Record<string, unknown>, keys: string[]): number | null {
  for (const key of keys) {
    const value = json[key];
    if (typeof value === 'number' && Number.isFinite(value)) return value;
  }
  return null;
}

export function resourceFromBackend(json: Record<string, unknown>): BackendResource {
  const grade = json.gb_grade ?? json.gbGrade ?? json.siteGrade ?? json.resource_class;
  return {
    ghi: numOf(json, ['ghi', 'ghiAnnual']),
    score: numOf(json, ['score', 'siteScore']),
    meanSpeed: numOf(json, ['mean_speed', 'windSpeedAnnual']),
    grade: grade == null || String(grade) === '' ? null : String(grade),
  };
}

export function shownResource(value: number | null, digits = 1): string {
  return value == null ? '—' : value.toFixed(digits);
}
