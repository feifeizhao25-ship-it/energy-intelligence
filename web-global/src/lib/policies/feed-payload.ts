/** Read GET /api/v1/policies. An unconnected feed is not an empty week of updates. */

export const POLICY_FEED_UNCONNECTED = 'No policy feed is connected. No regulatory item is listed.';

export interface PolicyFeedView {
  connected: boolean;
  rows: Record<string, unknown>[];
  note: string | null;
}

export function policyFeedFromPayload(payload: unknown): PolicyFeedView | null {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return null;
  const body = payload as Record<string, unknown>;
  if (body.connected === false) {
    const note = typeof body.note === 'string' && body.note.trim() ? body.note.trim() : POLICY_FEED_UNCONNECTED;
    return { connected: false, rows: [], note };
  }
  if (!Array.isArray(body.items)) return null;
  return {
    connected: true,
    rows: body.items.filter((item) => item && typeof item === 'object') as Record<string, unknown>[],
    note: null,
  };
}
