/** Body for POST /api/v1/reports/generate. Only the types and formats that route accepts. */

export const REPORT_TYPES = [
  { label: 'Feasibility', value: 'feasibility' },
  { label: 'Investment', value: 'investment' },
  { label: 'Compliance', value: 'compliance' },
  { label: 'ESG', value: 'esg' },
] as const;

export const REPORT_FORMATS = [
  { label: 'PDF', value: 'pdf' },
  { label: 'Word', value: 'docx' },
] as const;

export const REPORT_NEEDS_PROJECT = 'Enter a saved project id. No report was generated.';

export function reportGenerateBody(projectId: string, type: string, format: string): {
  project_id: string;
  report_type: string;
  format: string;
} | null {
  const id = projectId.trim();
  if (!id) return null;
  if (!REPORT_TYPES.some((item) => item.value === type)) return null;
  if (!REPORT_FORMATS.some((item) => item.value === format)) return null;
  return { project_id: id, report_type: type, format };
}
