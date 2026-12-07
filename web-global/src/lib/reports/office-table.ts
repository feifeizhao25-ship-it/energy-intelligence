export const OFFICE_DISCLAIMER =
  'This file lists only rows supplied by the caller. It does not add prices or returns.';

export const OFFICE_UNAVAILABLE =
  'Slide and spreadsheet files are not offered here. No rows were supplied, so none are created.';

export const REPORT_FORMATS = [{ label: 'PDF', value: 'pdf' }] as const;

export function officeTable(title: string, rows: string[][]): string[][] {
  const name = title.trim() || 'EnergyIQ';
  const body = rows.map((row) => row.map((cell) => String(cell ?? '')));
  return [[name], [OFFICE_DISCLAIMER], ...body];
}
