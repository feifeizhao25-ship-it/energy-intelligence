/** Map GET /api/v1/projects into list rows. IRR and LCOE stay blank unless the record already has them. */

export interface ListedProject {
  id: string;
  name: string;
  type: string;
  capacityMw: number | null;
  irr: number | null;
  lcoe: number | null;
  status: string;
  location: string;
  updated: string;
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : null;
}

function listFrom(payload: unknown): Record<string, unknown>[] | null {
  if (Array.isArray(payload)) return payload.filter((item) => item && typeof item === 'object') as Record<string, unknown>[];
  const body = asRecord(payload);
  if (!body) return null;
  if (typeof body.code === 'number' && body.code !== 0) return null;
  const data = body.data ?? body.items ?? body.projects;
  if (!Array.isArray(data)) return null;
  return data.filter((item) => item && typeof item === 'object') as Record<string, unknown>[];
}

function technologyLabel(value: string): string {
  const key = value.toLowerCase();
  if (key === 'solar' || key === 'pv') return 'PV';
  if (key === 'wind') return 'Wind';
  if (key === 'storage') return 'Storage';
  if (key === 'hybrid') return 'Hybrid';
  return value;
}

function num(value: unknown): number | null {
  const number = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(number) ? number : null;
}

export function projectsFromPayload(payload: unknown): ListedProject[] | null {
  const rows = listFrom(payload);
  if (!rows) return null;
  return rows.map((row, index) => {
    const location = asRecord(row.location);
    const capacityKw = num(row.capacity_kw);
    const capacityMw = num(row.capacity_mw) ?? (capacityKw == null ? null : capacityKw / 1000);
    const address = location?.address ?? row.location;
    return {
      id: String(row.id ?? `project-${index}`),
      name: String(row.name ?? 'Untitled project'),
      type: technologyLabel(String(row.technology ?? row.type ?? '')),
      capacityMw,
      irr: num(row.irr),
      lcoe: num(row.lcoe),
      status: String(row.status ?? ''),
      location: address == null ? '' : String(address),
      updated: String(row.updated_at ?? row.updated ?? ''),
    };
  });
}

export function formatOptionalNumber(value: number | null, digits: number, suffix = ''): string {
  return value == null ? 'Not calculated' : `${value.toFixed(digits)}${suffix}`;
}
