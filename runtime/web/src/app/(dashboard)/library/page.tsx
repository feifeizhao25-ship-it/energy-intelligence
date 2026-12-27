'use client';

import { useEffect, useMemo, useState } from 'react';
import { BubbleSpeaker } from '@/components/ai/BubbleSpeaker';
import { EmptyState } from '@/components/ui/EmptyState';
import { HeroBanner } from '@/components/ui/HeroBanner';

interface Entry {
  id: string;
  title: string;
  summary: string;
  category?: string;
  publish_date?: string;
  source?: { title?: string; publisher?: string; url?: string; doc_no?: string };
}

export default function CnLibraryPage() {
  const [entries, setEntries] = useState<Entry[]>([]);
  const [notice, setNotice] = useState('');
  const [query, setQuery] = useState('');
  const [category, setCategory] = useState('全部');
  const [error, setError] = useState('');

  useEffect(() => {
    fetch('/api/library/published', { cache: 'no-store' })
      .then(async (res) => {
        const body = await res.json();
        if (!res.ok) throw new Error(body.error || '资料库加载失败');
        setEntries(body.entries || []);
        setNotice(body.notice || '');
      })
      .catch((err: unknown) => setError(err instanceof Error ? err.message : '资料库加载失败'));
  }, []);

  const categories = useMemo(() => ['全部', ...Array.from(new Set(entries.map((e) => e.category || '未分类')))], [entries]);
  const shown = entries.filter((entry) => {
    const hitCategory = category === '全部' || (entry.category || '未分类') === category;
    const hay = `${entry.title} ${entry.summary} ${entry.source?.publisher || ''} ${entry.source?.doc_no || ''}`.toLowerCase();
    return hitCategory && (!query.trim() || hay.includes(query.trim().toLowerCase()));
  });

  return (
    <div className="mx-auto max-w-5xl space-y-6 p-4 pb-16 text-slate-800">
      <HeroBanner
        src="/images/energy_library_archive.jpg"
        alt="政策与研究文献库专题封面"
        caption="政策与研究文献库"
      />
      <header>
        <h1 className="text-2xl font-black">政策与研究文献库</h1>
        <p className="mt-2 text-sm leading-6 text-slate-500">只展示已审核条目。每条都写明发布机构和原文链接。待审核资料不会出现在这里。</p>
      </header>
      <div className="flex flex-col gap-3 sm:flex-row">
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="检索标题、摘要、机构和文号"
          className="flex-1 rounded-xl border border-slate-200 px-4 py-2 text-sm"
        />
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="rounded-xl border border-slate-200 px-3 py-2 text-sm">
          {categories.map((item) => <option key={item}>{item}</option>)}
        </select>
      </div>
      {notice && <p className="rounded-xl bg-amber-50 px-4 py-3 text-sm text-amber-800">{notice}</p>}
      {error && <p className="rounded-xl bg-rose-50 px-4 py-3 text-sm text-rose-700">{error}</p>}
      {shown.length === 0 && !error && (
        <EmptyState
          title="没有符合条件的已审核资料。"
          detail="资料通过人工核对原文后才会出现在这里。待审核条目不会公开。下一步可以先去做一次测算，或打开资源地图。"
          imageSrc="/images/energy_empty_state.jpg"
          actionHref="/calculator/solar"
          actionLabel="去做光伏测算"
        />
      )}
      <div className="grid gap-4">
        {shown.map((entry) => (
          <article key={entry.id} className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-xs font-bold text-indigo-600">{entry.category || '资料'}</p>
                <h2 className="mt-1 text-lg font-bold">{entry.title}</h2>
              </div>
              <BubbleSpeaker id={`lib-${entry.id}`} text={`${entry.title}。${entry.summary}`} className="bg-white border-slate-200 text-slate-600" />
            </div>
            <p className="mt-3 text-sm leading-6 text-slate-600">{entry.summary}</p>
            <p className="mt-3 text-xs text-slate-500">
              出处：{entry.source?.publisher || '未注明机构'} · {entry.source?.title || '未注明文件'}
              {entry.source?.doc_no ? ` · ${entry.source.doc_no}` : ''}
              {entry.publish_date ? ` · 发布 ${entry.publish_date}` : ''}
            </p>
            {entry.source?.url && (
              <a className="mt-2 inline-block text-xs text-blue-600 underline" href={entry.source.url} target="_blank" rel="noreferrer">打开原文</a>
            )}
          </article>
        ))}
      </div>
    </div>
  );
}
