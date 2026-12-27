'use client';

import { useCallback, useEffect, useState } from 'react';
import { CheckCircle2, Loader2, XCircle } from 'lucide-react';

interface Item {
  id: string;
  title: string;
  summary?: string;
  review_status?: string;
  origin?: string;
  source?: { publisher?: string; url?: string; doc_no?: string };
}

export default function LibraryReviewPage() {
  const [items, setItems] = useState<Item[]>([]);
  const [state, setState] = useState<'loading' | 'ready' | 'forbidden' | 'error'>('loading');
  const [busyId, setBusyId] = useState<string | null>(null);
  const [message, setMessage] = useState('');

  const load = useCallback(async () => {
    setState('loading');
    try {
      const res = await fetch('/api/admin/library', { cache: 'no-store' });
      if (res.status === 401 || res.status === 404) { setState('forbidden'); return; }
      const body = await res.json();
      if (!res.ok) throw new Error();
      setItems(body.items || []);
      setState('ready');
    } catch {
      setState('error');
    }
  }, []);

  useEffect(() => { void load(); }, [load]);

  async function review(id: string, decision: 'APPROVED' | 'REJECTED') {
    setBusyId(id);
    setMessage('');
    try {
      const res = await fetch(`/api/admin/library/${id}/review`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ decision }),
      });
      const body = await res.json().catch(() => ({}));
      if (!res.ok) throw new Error(typeof body.error === 'string' ? body.error : '操作失败');
      setMessage(decision === 'APPROVED' ? '已批准发布' : '已退回，普通用户仍然看不到');
      await load();
    } catch (e) {
      setMessage(e instanceof Error ? e.message : '操作失败，请稍后重试');
    } finally {
      setBusyId(null);
    }
  }

  if (state === 'forbidden') {
    return <div className="mx-auto max-w-xl p-10 text-center text-slate-500">页面不存在或你没有访问权限。</div>;
  }

  return (
    <div className="mx-auto max-w-5xl space-y-6 p-4 pb-16 text-slate-800">
      <header>
        <h1 className="text-2xl font-black">文献库审核</h1>
        <p className="mt-2 text-sm leading-6 text-slate-500">新增资料默认「待审核」，普通用户看不到。只有在这里批准后才会发布。审核人取当前登录账号，不接受页面自报姓名。</p>
      </header>
      {message && <p role="status" className="rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">{message}</p>}
      {state === 'loading' && <div className="flex justify-center py-10"><Loader2 className="h-6 w-6 animate-spin text-slate-400" /></div>}
      {state === 'error' && <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">列表加载失败，请稍后重试。</p>}
      {state === 'ready' && items.length === 0 && <p className="rounded-xl border border-slate-100 bg-white px-4 py-8 text-center text-sm text-slate-500">没有待审核条目。</p>}
      {state === 'ready' && items.map((item) => (
        <article key={item.id} className="space-y-3 rounded-2xl border border-slate-200 bg-white p-5">
          <div className="flex items-start justify-between gap-2">
            <div>
              <h2 className="font-bold">{item.title}</h2>
              <p className="text-xs text-slate-500">{item.id} · {item.origin === 'staged' ? '暂存区' : '工作文档'} · {item.review_status || '待审核'}</p>
            </div>
            <span className="rounded-full bg-amber-50 px-3 py-1 text-xs font-bold text-amber-700">待审核</span>
          </div>
          {item.summary && <p className="text-sm leading-6 text-slate-600">{item.summary}</p>}
          <p className="text-xs text-slate-500">出处：{item.source?.publisher || '未注明'} {item.source?.doc_no || ''}</p>
          {item.source?.url && <a className="text-xs text-blue-600 underline" href={item.source.url} target="_blank" rel="noreferrer">打开原文</a>}
          <div className="flex gap-2">
            <button disabled={busyId === item.id} onClick={() => review(item.id, 'APPROVED')} className="inline-flex items-center gap-1 rounded-xl bg-emerald-600 px-4 py-2 text-sm font-bold text-white disabled:opacity-50">
              <CheckCircle2 className="h-4 w-4" />批准发布
            </button>
            <button disabled={busyId === item.id} onClick={() => review(item.id, 'REJECTED')} className="inline-flex items-center gap-1 rounded-xl border border-rose-200 bg-white px-4 py-2 text-sm font-bold text-rose-700 disabled:opacity-50">
              <XCircle className="h-4 w-4" />退回
            </button>
          </div>
        </article>
      ))}
    </div>
  );
}
