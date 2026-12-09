/** Read GET /api/v1/alerts. The payload is policy, project, and price sections, not a flat list. */

export const PRICE_ALERT_NOTE = 'No price-alert source is connected. No price alert is listed.';

export interface AlertRow {
  id: string;
  title: string;
  message?: string;
  severity?: string;
  created_at?: string;
}

export interface AlertView {
  rows: AlertRow[];
  priceNote: string | null;
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === 'object' && !Array.isArray(value) ? value as Record<string, unknown> : null;
}

function asList(value: unknown): Record<string, unknown>[] {
  return Array.isArray(value) ? value.filter((item) => item && typeof item === 'object') as Record<string, unknown>[] : [];
}

export function alertsFromPayload(payload: unknown): AlertView | null {
  const body = asRecord(payload);
  if (!body) return null;
  const policy = asRecord(body.policy);
  const project = asRecord(body.project);
  const price = asRecord(body.price);
  if (!policy && !project && !price) return null;

  const rows: AlertRow[] = [];
  for (const event of asList(project?.alerts)) {
    const message = event.message == null ? '' : String(event.message);
    rows.push({
      id: String(event.id ?? `project-${rows.length}`),
      title: message || 'Project alert',
      message: message || undefined,
      severity: event.severity == null ? undefined : String(event.severity),
      created_at: event.acknowledged_at == null ? undefined : String(event.acknowledged_at),
    });
  }
  for (const sub of asList(policy?.subscriptions)) {
    const province = String(sub.province ?? '').trim();
    const topic = String(sub.topic ?? '').trim();
    rows.push({
      id: String(sub.id ?? `subscription-${rows.length}`),
      title: topic || province || 'Policy subscription',
      message: [province, topic].filter(Boolean).join(' · ') || undefined,
      severity: 'info',
      created_at: sub.created_at == null ? undefined : String(sub.created_at),
    });
  }
  for (const rule of asList(policy?.rules)) {
    rows.push({
      id: String(rule.id ?? `rule-${rows.length}`),
      title: String(rule.name ?? 'Policy rule'),
      message: rule.enabled === false ? 'Disabled' : 'Enabled',
      severity: 'info',
      created_at: rule.last_triggered_at == null ? undefined : String(rule.last_triggered_at),
    });
  }
  return {
    rows,
    priceNote: price?.available === false ? PRICE_ALERT_NOTE : null,
  };
}
