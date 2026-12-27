import { NextResponse } from 'next/server';
import { requireReviewer } from '@/lib/admin/require-reviewer';

export async function POST(req: Request, { params }: { params: Promise<{ id: string }> }) {
  const auth = await requireReviewer();
  if (!auth.ok) return auth.response;
  const { id } = await params;
  const body = await req.json().catch(() => null);
  const decision = body?.decision;
  if (decision !== 'APPROVED' && decision !== 'REJECTED') {
    return NextResponse.json({ error: '请选择「通过」或「退回」' }, { status: 400 });
  }
  const base = (process.env.BACKEND_INTERNAL_URL || '').replace(/\/$/, '');
  if (!base) {
    return NextResponse.json({ error: '审核发布需要连接国内后端。' }, { status: 503 });
  }
  const token = process.env.NENGJIAN_INTERNAL_TOKEN || '';
  const action = decision === 'APPROVED' ? 'approve' : 'reject';
  const response = await fetch(`${base}/api/v1/library/internal/${encodeURIComponent(id)}/${action}`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { 'X-Internal-Token': token } : {}),
      'X-Reviewer-Id': auth.user.id,
      ...(auth.user.phone ? { 'X-Reviewer-Phone': auth.user.phone } : {}),
    },
    body: JSON.stringify({ note: String(body?.note || '') }),
  });
  const payload = await response.json().catch(() => ({}));
  if (!response.ok) {
    return NextResponse.json({ error: typeof payload.detail === 'string' ? payload.detail : '审核没有完成' }, { status: response.status });
  }
  return NextResponse.json({ success: true, entry: payload.data?.entry ?? payload.entry });
}
