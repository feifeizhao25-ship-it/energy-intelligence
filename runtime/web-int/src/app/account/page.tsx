'use client';

import { useState } from 'react';

export default function AccountPage() {
  const [phrase, setPhrase] = useState('');
  const [note, setNote] = useState('');

  const token = () => {
    if (typeof window === 'undefined') return '';
    return window.localStorage.getItem('auth_token') || window.localStorage.getItem('token') || '';
  };

  const exportData = async () => {
    const current = token();
    if (!current) {
      setNote('Sign in before exporting.');
      return;
    }
    const response = await fetch('/api/v1/privacy/export', { headers: { Authorization: `Bearer ${current}` } });
    if (!response.ok) {
      setNote('Export did not complete.');
      return;
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = 'account-export.json';
    link.click();
    URL.revokeObjectURL(url);
    setNote('Download started.');
  };

  const removeAccount = async () => {
    const current = token();
    if (!current) {
      setNote('Sign in before deleting the account.');
      return;
    }
    if (phrase !== 'DELETE') {
      setNote('Type DELETE in the box first.');
      return;
    }
    const response = await fetch('/api/v1/privacy/delete-account', {
      method: 'POST',
      headers: { Authorization: `Bearer ${current}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ confirm: 'DELETE' }),
    });
    setNote(response.ok ? 'Delete request finished.' : 'Delete did not complete.');
  };

  return (
    <main className="shell">
      <div className="eyebrow">Account tools</div>
      <h1>Export or delete</h1>
      <section className="card stack">
        <p>Download the JSON this workspace stores for the signed-in account, or delete that account. Payment records remain without your name or email. The privacy page is unchanged.</p>
        <button type="button" className="button secondary" onClick={exportData}>Download my data</button>
        <label>
          Confirmation
          <input value={phrase} onChange={(event) => setPhrase(event.target.value)} aria-label="Type DELETE" />
        </label>
        <button type="button" className="button" onClick={removeAccount}>Delete this account</button>
        {note ? <p>{note}</p> : null}
      </section>
    </main>
  );
}
