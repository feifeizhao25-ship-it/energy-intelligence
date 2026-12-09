'use client';

import { useEffect, useState, type FormEvent } from 'react';
import { Bell } from 'lucide-react';
import { PageHeader } from '@/components/ui/design-system';
import { POLICY_ALERT_EMPTY, alertPageSections } from '@/lib/alerts/page-sections';

export default function AlertsPage() {
    const [province, setProvince] = useState('上海');
    const [topic, setTopic] = useState('');
    const [email, setEmail] = useState(false);
    const [wecom, setWecom] = useState(false);
    const [message, setMessage] = useState('');
    const [payload, setPayload] = useState<unknown>(null);
    const sections = alertPageSections(payload);
    async function load() {
        const response = await fetch('/api/alerts');
        if (!response.ok) return;
        setPayload(await response.json());
    }
    useEffect(() => { load(); }, []);
    async function subscribe(event: FormEvent) {
        event.preventDefault();
        const response = await fetch('/api/alerts', {
            method: 'POST', headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ province, topic, email, wecom }),
        });
        const body = await response.json().catch(() => null);
        setMessage(response.ok ? `已订阅。站内匹配 ${body.data?.matched ?? 0} 条。${body.data?.email || ''}` : (body?.error || '订阅没有完成'));
        if (response.ok) load();
    }
    return (
        <main className="mx-auto min-w-0 max-w-3xl space-y-4">
            <PageHeader
                kicker="提醒"
                title="政策提醒"
                crumbs={[{ href: '/dashboard', label: '总览' }, { href: '/alerts', label: '提醒' }]}
                summary="只匹配已审核政策。未勾选的通道不会外发，这里也不编造新增条数。"
            />
            <form onSubmit={subscribe} className="ei-panel space-y-3">
                <h2 className="flex items-center gap-2 text-sm font-semibold"><Bell className="h-4 w-4" aria-hidden="true" />订阅条件</h2>
                <label className="block text-sm">省份<input className="mt-1 w-full rounded-xl border border-[var(--line)] bg-[var(--paper)] px-3 py-2" value={province} onChange={(event) => setProvince(event.target.value)} /></label>
                <label className="block text-sm">主题或文号<input className="mt-1 w-full rounded-xl border border-[var(--line)] bg-[var(--paper)] px-3 py-2" value={topic} onChange={(event) => setTopic(event.target.value)} /></label>
                <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={email} onChange={(event) => setEmail(event.target.checked)} />邮件（需配置发信，默认不发）</label>
                <label className="flex items-center gap-2 text-sm"><input type="checkbox" checked={wecom} onChange={(event) => setWecom(event.target.checked)} />企业微信（需配置应用，默认不发）</label>
                <p className="text-xs text-[var(--ink-soft)]">同一用户一小时最多 5 条。未勾选的通道不会外发。</p>
                <button className="rounded-xl bg-[var(--accent-solid)] px-4 py-2 text-sm font-semibold text-white">订阅</button>
                {message ? <p className="text-sm">{message}</p> : null}
            </form>
            <section>
                <h2 className="text-sm font-semibold">政策提醒</h2>
                {sections.notices.length === 0 ? <p className="ei-empty">{POLICY_ALERT_EMPTY}</p> : (
                    <ul className="space-y-2">{sections.notices.map((notice) => <li key={notice.id} className="ei-panel"><div className="font-medium">{notice.title}</div><p className="text-sm text-[var(--ink-soft)]">{notice.body}</p></li>)}</ul>
                )}
            </section>
            <section>
                <h2 className="text-sm font-semibold">项目告警</h2>
                {sections.projectAlerts.length === 0 ? <p className="ei-empty">{sections.projectNote}</p> : (
                    <ul className="space-y-2">{sections.projectAlerts.map((notice) => <li key={notice.id} className="ei-panel"><div className="font-medium">{notice.title}</div>{notice.body && notice.body !== notice.title ? <p className="text-sm text-[var(--ink-soft)]">{notice.body}</p> : null}</li>)}</ul>
                )}
            </section>
            <section>
                <h2 className="text-sm font-semibold">电价提醒</h2>
                <p className="ei-empty" data-testid="price-alert-note">{sections.priceNote}</p>
            </section>
        </main>
    );
}
