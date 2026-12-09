'use client';

import { useCallback, useEffect, useState } from 'react';
import { API_BASE, HttpStatusError, fetchJson } from '../lib/config';
import { policyFeedFromPayload } from '../lib/policies/feed-payload';
import { failureFromStatus, type FetchFailure } from '../lib/service-notice';

export function usePolicyFeed() {
  const [state, setState] = useState<'loading' | 'ready' | 'unavailable'>('loading');
  const [failure, setFailure] = useState<FetchFailure | null>(null);
  const [rows, setRows] = useState<Record<string, unknown>[]>([]);
  const [note, setNote] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setState('loading');
    try {
      const payload = await fetchJson(`${API_BASE}/api/v1/policies`);
      const view = policyFeedFromPayload(payload);
      if (!view) throw new Error('unrecognized payload');
      setFailure(null);
      setRows(view.rows);
      setNote(view.note);
      setState('ready');
    } catch (error) {
      setRows([]);
      setNote(null);
      setFailure(error instanceof HttpStatusError ? failureFromStatus(error.status) : 'offline');
      setState('unavailable');
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  return { state, failure, rows, note, reload };
}
