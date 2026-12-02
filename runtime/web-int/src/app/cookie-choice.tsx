'use client';

import { useEffect, useState } from 'react';

const KEY = 'eig.cookie-choice';

export default function CookieChoice() {
  const [choice, setChoice] = useState<string | null>('pending');

  useEffect(() => {
    setChoice(window.localStorage.getItem(KEY));
  }, []);

  if (choice === 'pending' || choice === 'session' || choice === 'extra') return null;

  const save = (value: 'session' | 'extra') => {
    window.localStorage.setItem(KEY, value);
    setChoice(value);
  };

  return (
    <section className="shell" style={{ paddingTop: 18, paddingBottom: 0 }} aria-label="Cookie choice">
      <div className="card">
        <div className="eyebrow">Browser storage</div>
        <p>A session is stored only after you sign in. Extra browser storage stays off until you opt in. This note is not the privacy policy.</p>
        <div className="actions">
          <button type="button" className="button secondary" onClick={() => save('session')}>Keep session only</button>
          <button type="button" className="button" onClick={() => save('extra')}>Allow extra storage</button>
        </div>
      </div>
    </section>
  );
}
