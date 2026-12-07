export type ProjectPoint = { id: string; label: string; lat: number; lng: number };

function pointOf(row: Record<string, unknown>, fallbackLabel: string): ProjectPoint | null {
  const lat = Number(row.lat ?? row.latitude);
  const lng = Number(row.lng ?? row.longitude);
  if (!Number.isFinite(lat) || !Number.isFinite(lng)) return null;
  if (lat === 0 && lng === 0) return null;
  if (Math.abs(lat) > 90 || Math.abs(lng) > 180) return null;
  const name = String(row.name ?? '').trim();
  return { id: String(row.id ?? name), label: name || fallbackLabel, lat, lng };
}

export function projectMapPoints(rows: Array<Record<string, unknown>>): ProjectPoint[] {
  const points: ProjectPoint[] = [];
  for (const row of rows) {
    const project = pointOf(row, 'Untitled project');
    if (project) points.push(project);
    const stations = Array.isArray(row.stations) ? row.stations : [];
    for (const station of stations) {
      if (!station || typeof station !== 'object') continue;
      const point = pointOf(station as Record<string, unknown>, 'Untitled station');
      if (point) points.push(point);
    }
  }
  return points;
}
