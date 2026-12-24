'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { Bell } from 'lucide-react';
import { PageHeader } from '@/components/ui/design-system';

const TECHS = ['光伏', '储能', '风电', '电价政策'] as const;

type Subscription = { id: string; province: string; topic: string; tech?: string };
type ChangeItem = {
    sourceId: string;
    title: string;
    publishedAt: string;
    effectiveDate: string | null;
    sourceUrl: string;
    sourceUrlNote: string;
    diff: {
        summary: string;
        added: Array<{ key: string; body: string }>;
        removed: Array<{ key: string; body: string }>;
        modified: Array<{ key: string; before: string; after: string }>;
    };
};

export default function AlertsPage() {
    const [province, setProvince] = useState('江苏');
    const [tech, setTech] = useState<(typeof TECHS)[number]>('光伏');
    const [email, setEmail] = useState(false);
    const [wecom, setWecom] = useState(false);
    const [message, setMessage] = useState('');
    const [subscriptions, setSubscriptions] = useState<Subscription[]>([]);
    const [changes, setChanges] = useState<ChangeItem[]>([]);
    const [emptyMessage, setEmptyMessage] = useState('暂无新增真实政策变更。可继续管理订阅，系统不会编造发文或红头文件。');

    async function load() {
        const response = await fetch('/api/alerts');
        if (!response.ok) return;
        const body = await response.json();
        setSubscriptions(body.data?.subscriptions || []);
        setChanges(body.data?.changes || []);
        if (body.data?.emptyMessage) setEmptyMessage(body.data.emptyMessage);
    }
    useEffect(() => { load(); }, []);

    async function subscribe(event: FormEvent) {
        event.preventDefault();
        const response = await fetch('/api/alerts', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ province, tech, topic: tech, email, wecom }),
        });
        const body = await response.json().catch(() => null);
        setMessage(response.ok ? `已订阅${province}${tech}。${body.data?.email || ''}` : (body?.error || '订阅没有完成'));
        if (response.ok) load();
    }

    async function remove(id: string) {
        const response = await fetch(`/api/alerts?id=${encodeURIComponent(id)}`, { method: 'DELETE' });
        if (response.ok) load();
    }

    return (
        <main className="mx-auto min-w-0 max-w-3xl space-y-4">
            <PageHeader
                kicker="提醒"
                title="政策变更预警"
                crumbs={[{ href: '/dashboard', label: '总览' }, { href: '/alerts', label: '预警' }]}
                summary="按省份和技术方向订阅。只有已发布的真实变更才会展示条款差异、生效日期和官方原文链接。"
            />
            <form onSubmit={subscribe} className="ei-panel space-y-3">
                <h2 className="flex items-center gap-2 text-sm font-semibold"><Bell className="h-4 w-4" aria-hidden="true" />订阅条件</h2>
                <label className="block text-sm">省份<input className="mt-1 w-full rounded-xl border border-[var(--line)] bg-[var(--paper)] px-3 py-2" value={province} onChange={(event) => setProvince(event.target.value)} /></label>
                <fieldset className="space-y-2">
                    <legend className="text-sm">技术方向</legend>
                    <div className="flex flex-wrap gap-2">
                        {TECHS.map((item) => (
                            <button key={item} type="button" onClick={() => setTech(item)} className={`rounded-full px-3 py-1 text-sm ${tech === item ? 'bg-[var(--accent-solid)] text-white' : 'border border-[var(--line)]'}`}>{item}</button>
                        ))}
                    </div>
                </fieldset>
                <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={email} onChange={(event) => setEmail(event.target.checked)} />邮件（需配置发信，默认不发）</label>
                <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={wecom} onChange={(event) => setWecom(event.target.checked)} />企业微信（需配置应用，默认不发）</label>
                <p className="text-xs text-[var(--ink-soft)]">同一用户一小时最多 5 条。未勾选的通道不会外发。</p>
                <button className="rounded-xl bg-[var(--accent-solid)] px-4 py-2 text-sm font-semibold text-white">订阅</button>
                {message ? <p className="text-sm">{message}</p> : null}
            </form>
            <section className="ei-panel space-y-2">
                <h2 className="text-sm font-semibold">订阅管理</h2>
                {subscriptions.length === 0 ? <p className="ei-empty">还没有订阅。选择省份和技术方向后即可添加。</p> : (
                    <ul className="space-y-2">{subscriptions.map((row) => (
                        <li key={row.id} className="flex items-center justify-between gap-3 text-sm">
                            <span>{row.province} · {row.tech || row.topic || '未选方向'}</span>
                            <button type="button" className="text-red-600" onClick={() => remove(row.id)}>取消订阅</button>
                        </li>
                    ))}</ul>
                )}
            </section>
            {changes.length === 0 ? <p className="ei-empty">{emptyMessage}</p> : (
                <ul className="space-y-3">{changes.map((item) => (
                    <li key={item.sourceId} className="ei-panel space-y-2">
                        <div className="font-medium">{item.title}</div>
                        <p className="text-sm text-[var(--ink-soft)]">发布时间：{item.publishedAt || '未标注'}；生效日期：{item.effectiveDate || '未标注'}</p>
                        {item.sourceUrl ? <p className="break-all text-sm">官方原文：<a className="underline" href={item.sourceUrl} target="_blank" rel="noreferrer">{item.sourceUrl}</a></p> : <p className="text-sm">{item.sourceUrlNote}</p>}
                        <p className="text-sm">{item.diff.summary}</p>
                        {item.diff.modified.map((clause) => (
                            <div key={clause.key} className="rounded-lg bg-[var(--paper)] p-3 text-sm">
                                <div className="font-medium">{clause.key}</div>
                                <p>变更前：{clause.before}</p>
                                <p>变更后：{clause.after}</p>
                            </div>
                        ))}
                        {item.diff.added.map((clause) => <p key={`add-${clause.key}`} className="text-sm">新增 {clause.key}：{clause.body}</p>)}
                        {item.diff.removed.map((clause) => <p key={`del-${clause.key}`} className="text-sm">删除 {clause.key}：{clause.body}</p>)}
                    </li>
                ))}</ul>
            )}
        </main>
    );
}
