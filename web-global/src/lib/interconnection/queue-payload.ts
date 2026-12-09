/** Read GET /api/v1/interconnection/queue. An unconnected feed is not an empty project list. */

export const QUEUE_UNCONNECTED = 'No interconnection queue is connected. No position is listed.';

export interface QueueView {
  connected: boolean;
  rows: Record<string, unknown>[];
  note: string | null;
}

export function queueFromPayload(payload: unknown): QueueView | null {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return null;
  const body = payload as Record<string, unknown>;
  if (body.connected === false) {
    const note = typeof body.note === 'string' && body.note.trim() ? body.note.trim() : QUEUE_UNCONNECTED;
    return { connected: false, rows: [], note };
  }
  if (!Array.isArray(body.items)) return null;
  return {
    connected: true,
    rows: body.items.filter((item) => item && typeof item === 'object') as Record<string, unknown>[],
    note: null,
  };
}
