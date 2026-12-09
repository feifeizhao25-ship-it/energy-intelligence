'use client';

import { useCallback, useEffect, useState } from 'react';
import { alertsFromPayload, type AlertRow } from '../lib/alerts/from-payload';
import { API_BASE, HttpStatusError, fetchJson } from '../lib/config';
import { failureFromStatus, type FetchFailure } from '../lib/service-notice';

export function useAlertFeed() {
  const [state, setState] = useState<'loading' | 'ready' | 'unavailable'>('loading');
  const [failure, setFailure] = useState<FetchFailure | null>(null);
  const [rows, setRows] = useState<AlertRow[]>([]);
  const [priceNote, setPriceNote] = useState<string | null>(null);

  const reload = useCallback(async () => {
    setState('loading');
    try {
      const payload = await fetchJson(`${API_BASE}/api/v1/alerts`);
      const view = alertsFromPayload(payload);
      if (!view) throw new Error('unrecognized payload');
      setFailure(null);
      setRows(view.rows);
      setPriceNote(view.priceNote);
      setState('ready');
    } catch (error) {
      setRows([]);
      setPriceNote(null);
      setFailure(error instanceof HttpStatusError ? failureFromStatus(error.status) : 'offline');
      setState('unavailable');
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  return { state, failure, rows, priceNote, reload };
}
