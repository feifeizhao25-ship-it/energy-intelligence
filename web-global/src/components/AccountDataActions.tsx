'use client';

import { useState } from 'react';

import { Button, Card } from '@energy-intelligence/ui-web';

import { deleteAccount, downloadAccountExport } from '@/lib/privacy/accountActions';
import { readStoredAuthToken } from '@/lib/api';

export default function AccountDataActions() {
  const [confirmText, setConfirmText] = useState('');
  const [message, setMessage] = useState('');

  const token = () => readStoredAuthToken();

  const onExport = async () => {
    const current = token();
    if (!current) {
      setMessage('Sign in before exporting your account data.');
      return;
    }
    try {
      const blob = await downloadAccountExport(current);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = 'energyiq-account.json';
      link.click();
      URL.revokeObjectURL(url);
      setMessage('Download started.');
    } catch {
      setMessage('Export did not complete. Sign in and try again.');
    }
  };

  const onDelete = async () => {
    const current = token();
    if (!current) {
      setMessage('Sign in before deleting your account.');
      return;
    }
    if (confirmText !== 'DELETE') {
      setMessage('Type DELETE to confirm.');
      return;
    }
    try {
      await deleteAccount(current);
      setMessage('The account delete request finished. Sign in again if the session is still open.');
    } catch {
      setMessage('Delete did not complete.');
    }
  };

  return (
    <Card title="Your data" padding="lg">
      <div className="space-y-3">
        <p className="text-[13px] text-[var(--text-secondary)]">
          Export a JSON copy of the account data this product stores, or delete the account. Payment records stay on file without your name or email. This screen does not replace the privacy text.
        </p>
        <Button type="button" variant="secondary" onClick={onExport}>Export my data</Button>
        <label className="block text-[12px] text-[var(--text-secondary)]" htmlFor="delete-confirm">
          Type DELETE to delete the account
          <input
            id="delete-confirm"
            value={confirmText}
            onChange={(event) => setConfirmText(event.target.value)}
            className="mt-1 h-9 w-full max-w-[240px] rounded-[var(--radius-md)] border border-[var(--border-default)] bg-[var(--bg-primary)] px-3 text-[14px]"
          />
        </label>
        <Button type="button" variant="ghost" onClick={onDelete}>Delete account</Button>
        {message ? <p className="text-[12px] text-[var(--text-secondary)]">{message}</p> : null}
      </div>
    </Card>
  );
}
