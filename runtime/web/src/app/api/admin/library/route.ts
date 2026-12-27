import { NextResponse } from 'next/server';
import { requireReviewer } from '@/lib/admin/require-reviewer';
import { pendingCnEntries } from '@/lib/library/cn-library';

function backendBase(): string {
  return (process.env.BACKEND_INTERNAL_URL || '').replace(/\/$/, '');
}

export async function GET() {
  const auth = await requireReviewer();
  if (!auth.ok) return auth.response;
  const base = backendBase();
  if (base) {
    const token = process.env.NENGJIAN_INTERNAL_TOKEN || '';
    const response = await fetch(`${base}/api/v1/library/internal/pending`, {
      headers: {
        ...(token ? { 'X-Internal-Token': token } : {}),
        'X-Reviewer-Id': auth.user.id,
        ...(auth.user.phone ? { 'X-Reviewer-Phone': auth.user.phone } : {}),
      },
      cache: 'no-store',
    });
    const body = await response.json().catch(() => ({}));
    if (response.ok) return NextResponse.json(body.data ?? body);
  }
  const items = pendingCnEntries();
  return NextResponse.json({ items, count: items.length, edition: 'cn', local: true });
}
