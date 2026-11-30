'use client';

import { useEffect, useState } from 'react';

import { readCookieChoice, writeCookieChoice, type CookieChoice } from '@/lib/privacy/cookieChoice';

export default function CookieChoiceBar() {
  const [choice, setChoice] = useState<CookieChoice | 'pending' | null>('pending');

  useEffect(() => {
    setChoice(readCookieChoice(window.localStorage));
  }, []);

  if (choice === 'pending' || choice) return null;

  const pick = (next: CookieChoice) => {
    writeCookieChoice(window.localStorage, next);
    setChoice(next);
  };

  return (
    <div
      role="dialog"
      aria-label="Cookie choice"
      className="fixed inset-x-4 bottom-4 z-50 mx-auto flex max-w-3xl flex-col gap-3 rounded-2xl border border-[var(--border-default)] bg-[var(--bg-primary)] p-4 shadow-lg md:flex-row md:items-center"
    >
      <p className="text-[13px] leading-5 text-[var(--text-secondary)]">
        EnergyIQ keeps a sign-in session in this browser. Optional cookies stay off until you allow them. This is a preference, not a published privacy policy.
      </p>
      <div className="flex shrink-0 gap-2">
        <button type="button" className="rounded-lg border border-[var(--border-default)] px-3 py-2 text-[13px]" onClick={() => pick('necessary')}>
          Session only
        </button>
        <button type="button" className="rounded-lg bg-[var(--color-brand-600)] px-3 py-2 text-[13px] text-white" onClick={() => pick('optional')}>
          Allow optional
        </button>
      </div>
    </div>
  );
}
