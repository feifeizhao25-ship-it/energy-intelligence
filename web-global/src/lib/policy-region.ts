type RegionRow = { region?: unknown; jurisdiction?: unknown; level?: unknown };

function regionOf(row: RegionRow): string {
  const value = row.region ?? row.jurisdiction ?? row.level;
  return typeof value === 'string' ? value.trim() : '';
}

export function policiesForRegion<T extends RegionRow>(rows: T[], region: string): T[] {
  const wanted = region.trim();
  if (!wanted || wanted === 'All') return rows;
  return rows.filter((row) => regionOf(row) === wanted);
}

export function policyRegionOptions(rows: RegionRow[]): string[] {
  return [...new Set(rows.map(regionOf).filter((value) => value.length > 0))].sort();
}
