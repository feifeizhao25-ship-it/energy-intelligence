'use client';

import React, { Suspense, useCallback, useEffect, useState } from 'react';
import Image from 'next/image';
import Link from 'next/link';
import {
    Zap,
    Wind,
    Battery,
    FileText,
    ChevronRight,
    Bell,
    Calendar,
    Plug,
    Landmark,
    Gauge,
    CloudOff,
    RefreshCw,
} from 'lucide-react';
import { cn } from '@/lib/utils';
import { PageShell, type ShellFact } from '@/components/layout/PageShell';
import { DashboardSkeleton } from '@/components/ui/Skeleton';
import { BuildStamp } from '@/components/layout/BuildStamp';
import type { Personalization, ModuleId } from '@/lib/dashboard/personalization';
import { DISMISSIBLE_TIPS as DISMISSIBLE, RECENT_WORK_EMPTY, projectCountFact, recentWorkDetail, recentWorkTitle } from '@/lib/dashboard/personal-summary';
import { policyLibraryEmptyCopy } from '@/lib/policy/empty-copy';
import { EmptyState } from '@/components/ui/EmptyState';
import { HeroBanner } from '@/components/ui/HeroBanner';

// ---------------------------------------------------------------------------
// 数据来源：GET /api/dashboard —— 只包含当前登录用户自己的项目、测算、电站、额度。
// 原来这里对每个用户都展示内置演示人设（「你好，陈欣」「第 1 天」），
// 真实用户打开工作台看到的是一位虚构用户的名字和内容。
// ---------------------------------------------------------------------------

interface PersonalDashboard {
    greeting: string;
    plan: { code: string; expiresAt: string | null; expiresOn: string | null; expiringSoon: boolean };
    counts: { projects: number; calculations: number; savedEstimates?: number; savedPapers: number; stations: number };
    recentProjects: { id: string; name: string; type: string; capacity: number | null; reportStatus: string; updatedAt: string; href?: string }[];
    stationAlerts: { id: string; name: string; status: string; lastUpdated: string | null }[];
    usage: { type: string; used: number; limit: number }[];
    nextActions: { id: string; title: string; reason: string; href: string }[];
    personalization?: Personalization;
}

const PLAN_NAMES: Record<string, string> = {
    FREE: '免费', PRO: '标准·数据库订阅', MAINTENANCE: '运维版（已停售）', FULL: '专业', TEAM: '团队', ENTERPRISE: '上限档',
};

// 静态导航（非编造数据，沿用原页面设计）
const quickActions = [
    { id: 'calc', title: '光伏测算', icon: Zap, color: 'amber', link: '/calculator/solar' },
    { id: 'wind', title: '风电测算', icon: Wind, color: 'cyan', link: '/calculator/wind' },
    { id: 'storage', title: '储能测算', icon: Battery, color: 'emerald', link: '/calculator/storage' },
    { id: 'report', title: '生成报告', icon: FileText, color: 'purple', link: '/my/stations' },
];

function orderQuickActions(order?: string[]) {
    if (!order) return quickActions;
    return [...quickActions].sort((a, b) => order.indexOf(a.id) - order.indexOf(b.id));
}

function FocusCardView({ focus, roleLabel }: { focus: NonNullable<Personalization['focus']>; roleLabel: string | null }) {
    return (
        <Link href={focus.href} data-testid="focus-card" className="block bg-gradient-to-br from-green-600 to-emerald-600 rounded-2xl p-4 text-white shadow-sm">
            <div className="text-[11px] text-white/70 mb-1">当前关注{roleLabel ? `：${roleLabel}` : ''}</div>
            <div className="font-bold">{focus.title}</div>
            <div className="text-xs text-white/80 mt-1">{focus.reason}</div>
        </Link>
    );
}

function TariffCard({ tariff, provinceSource }: { tariff: NonNullable<Personalization['tariff']>; provinceSource: Personalization['provinceSource'] }) {
    return (
        <div id="tariff" data-testid="tariff-card" className="ei-panel">
            <div className="flex items-center gap-2 font-bold text-[var(--ink)] mb-1"><Plug className="w-4 h-4 text-green-600" />{tariff.province}电价</div>
            <p className="text-[11px] text-[var(--text-muted)] mb-2">{provinceSource === '项目所在地' ? '省份根据你最近项目的所在地推断，可在设置中修改' : '省份来自你的设置'}</p>
            {tariff.status === 'ok' ? (
                <>
                    <div className="grid grid-cols-3 gap-2 text-center">
                        {[['峰', tariff.peak], ['平', tariff.flat], ['谷', tariff.valley]].map(([label, value]) => (
                            <div key={label as string} className="rounded-xl bg-slate-50 py-2">
                                <div className="text-[11px] text-[var(--text-muted)]">{label}时</div>
                                <div className="font-bold tabular-nums text-slate-800">{typeof value === 'number' ? value : '—'}</div>
                            </div>
                        ))}
                    </div>
                    <p className="mt-2 text-[11px] leading-5 text-slate-500">
                        单位：元/千瓦时（俗称元/度，不是分/千瓦时）。{tariff.coalBenchmarkPrice !== null && `燃煤发电基准价 ${tariff.coalBenchmarkPrice}（新能源上网电价已市场化，仅作参考）。`}
                        {tariff.sourceStatus}，{tariff.asOfLabel}{tariff.staleNote ? `，${tariff.staleNote}` : ''}。
                    </p>
                </>
            ) : (
                <p className="text-sm text-slate-600">{tariff.message}</p>
            )}
        </div>
    );
}

function PolicyCard({ p }: { p: Personalization }) {
    const empty = policyLibraryEmptyCopy({ province: p.province });
    return (
        <div id="policies" data-testid="policy-card" className="ei-panel">
            <div className="flex items-center gap-2 font-bold text-[var(--ink)] mb-1"><Landmark className="w-4 h-4 text-green-600" />{p.province ? `${p.province}政策` : '已审核政策'}</div>
            <p className="text-[11px] text-[var(--text-muted)] mb-2">只显示经人工审核通过的政策</p>
            {p.milestones.length > 0 && (
                <div className="mb-2">
                    <div className="flex items-center gap-1 text-xs font-bold text-slate-700 mb-1"><Calendar className="w-3.5 h-3.5" />近期政策节点</div>
                    {p.milestones.map(m => (
                        <div key={`${m.policyId}-${m.kind}`} className="flex justify-between gap-2 py-1 text-xs">
                            <span className="text-slate-700">{m.title}{m.docNumber ? `（${m.docNumber}）` : ''}</span>
                            <span className={cn('whitespace-nowrap font-bold', m.daysFromNow >= 0 ? 'text-green-700' : 'text-[var(--text-muted)]')}>
                                {m.date} {m.kind}{m.daysFromNow > 0 ? `（${m.daysFromNow} 天后）` : m.daysFromNow === 0 ? '（今天）' : ''}
                            </span>
                        </div>
                    ))}
                </div>
            )}
            {p.policies.length === 0 ? (
                <EmptyState title={empty.title} detail={empty.detail} imageSrc="/images/energy_empty_dashboard_policy.jpg" />
            ) : p.policies.map(item => (
                <div key={item.id} className="py-1 text-xs text-slate-600">
                    {item.sourceUrl ? <a href={item.sourceUrl} target="_blank" rel="noreferrer" className="underline">{item.title}</a> : item.title}
                    {item.docNumber ? `（${item.docNumber}）` : ''}
                </div>
            ))}
        </div>
    );
}

function PersonalizationNote({ p }: { p: Personalization }) {
    return (
        <details className="ei-panel px-4 py-3 text-[11px] text-[var(--ink-soft)]">
            <summary className="cursor-pointer font-bold text-slate-600">{p.personalized ? '为什么这样展示' : '个性化已关闭'}</summary>
            <ul className="mt-2 list-disc pl-4 space-y-1">{p.reasons.map(r => <li key={r}>{r}</li>)}</ul>
            <Link href="/settings#personalization" className="mt-2 inline-block text-green-700 underline">在设置中修改角色、省份或关闭个性化</Link>
        </details>
    );
}

function DashboardContent() {
    const [data, setData] = useState<PersonalDashboard | null>(null);
    const [status, setStatus] = useState<'loading' | 'ready' | 'error' | 'signed-out'>('loading');

    const load = useCallback(async () => {
        setStatus('loading');
        try {
            const res = await fetch('/api/dashboard', { cache: 'no-store' });
            if (res.status === 401) {
                setData(null);
                setStatus('signed-out');
                return;
            }
            const body = await res.json();
            if (!res.ok || !body?.data) throw new Error('dashboard');
            setData(body.data as PersonalDashboard);
            setStatus('ready');
        } catch {
            setData(null);
            setStatus('error');
        }
    }, []);

    useEffect(() => { load(); }, [load]);

    // 「不再提示」：先在页面上隐藏，再告诉服务端（30 天内不再出现）；失败也不影响使用
    const [hidden, setHidden] = useState<string[]>([]);
    const dismissTip = useCallback((id: string) => {
        setHidden(h => [...h, id]);
        fetch('/api/dashboard/tips', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ id }) }).catch(() => undefined);
    }, []);

    if (status === 'loading') {
        return <DashboardSkeleton />;
    }

    const paid = data && data.plan.code !== 'FREE';
    const projectFact = data ? projectCountFact(data.counts) : { label: '项目', value: '—' };
    const facts: [ShellFact, ShellFact, ShellFact] = [
        projectFact,
        { label: '测算', value: data ? String(data.counts.calculations) : '—' },
        { label: '档位', value: data ? (PLAN_NAMES[data.plan.code] ?? '免费') : '—' },
    ];

    return (
        <PageShell
            title="总览"
            crumbs={[{ href: '/', label: '首页' }, { href: '/dashboard', label: '总览' }]}
            summary={data?.greeting || '工作台按角色模板排列已审核的事实和测算入口。'}
            facts={facts}
            aside={(
                <div className="space-y-3">
                    <Link href="/settings" className="block rounded-xl border border-[var(--line)] px-3 py-2 text-sm">设置</Link>
                    {data ? <p className="text-xs text-[var(--ink-soft)]">到期日 {data.plan.expiresOn || '未设置'}</p> : null}
                    {!paid && (
                        <Link href="/pricing" className="block rounded-xl bg-[var(--moss)] px-3 py-3 text-sm text-white">
                            查看档位说明
                        </Link>
                    )}
                    <div className="rounded-xl border border-[var(--line)] p-3">
                        <div className="mb-2 text-sm font-semibold">快速操作</div>
                        <div className="grid grid-cols-2 gap-2">
                            {orderQuickActions(data?.personalization?.quickActionOrder).map(action => (
                                <Link key={action.id} href={action.link} className="rounded-lg bg-[var(--paper)] px-2 py-2 text-xs font-semibold">
                                    {action.title}
                                </Link>
                            ))}
                        </div>
                    </div>
                    <Link href="/assistant" className="block rounded-xl border border-[var(--line)] p-3 text-sm">
                        <div className="font-semibold">能源助手</div>
                        <div className="text-xs text-[var(--ink-soft)]">解答已收录范围内的问题</div>
                    </Link>
                    <BuildStamp />
                </div>
            )}
        >
            <div className="ei-module-stack">
                <HeroBanner
                    src="/images/energy_hero_banner.jpg"
                    alt="光伏、海上风电与储能主视觉"
                    caption="光伏、风电、储能项目统一管理"
                />
                <a href="/map" className="block overflow-hidden rounded-2xl border border-[var(--line)]">
                    <Image src="/images/energy_map_card.jpg" alt="能源地图与数据洞察" width={1152} height={864} className="aspect-[4/3] max-h-80 w-full object-cover object-top" />
                    <div className="px-4 py-3 text-sm font-semibold">打开能源地图与选址洞察</div>
                </a>
                {status === 'signed-out' ? (
                    <div className="ei-error flex flex-col items-center p-8 text-center">
                        <div className="font-bold text-[var(--ink)] mb-1">请先登录</div>
                        <p className="text-xs text-[var(--text-muted)] mb-5">登录后才能看到你自己的工作台。未登录不是登录失效。</p>
                        <Link href="/login" className="flex items-center gap-2 px-4 py-2 bg-green-800 text-white text-sm font-bold rounded-xl">去登录</Link>
                    </div>
                ) : status === 'error' || !data ? (
                    <div className="ei-error flex flex-col items-center p-8 text-center">
                        <div className="w-14 h-14 bg-slate-100 rounded-2xl flex items-center justify-center mb-4">
                            <CloudOff className="w-7 h-7 text-[var(--text-muted)]" />
                        </div>
                        <div className="font-bold text-[var(--ink)] mb-1">工作台暂时无法加载</div>
                        <p className="text-xs text-[var(--text-muted)] mb-5">请稍后重试；如果刚刚登录，可刷新页面。</p>
                        <button onClick={load} className="flex items-center gap-2 px-4 py-2 bg-green-800 text-white text-sm font-bold rounded-xl hover:bg-green-900 transition-colors">
                            <RefreshCw className="w-4 h-4" />重试
                        </button>
                    </div>
                ) : (
                    <>
                        {(() => {
                            const p = data.personalization;
                            const modules: Record<ModuleId, React.ReactNode> = {
                                focus: p?.focus ? <FocusCardView key="focus" focus={p.focus} roleLabel={p.roleLabel} /> : null,
                                nextActions: (<>
                        {data.nextActions.length > 0 && (
                            <div className="ei-panel">
                                <div className="font-bold text-[var(--ink)] mb-1">接下来可以做</div>
                                <p className="text-[11px] text-[var(--text-muted)] mb-2">根据你自己的项目、测算与额度生成</p>
                                <div className="divide-y divide-slate-100">
                                    {data.nextActions.filter(a => !hidden.includes(a.id)).map(action => (
                                        <div key={action.id} className="flex items-center gap-1 -mx-2">
                                            <Link href={action.href} className="flex flex-1 min-w-0 items-center justify-between py-3 hover:bg-slate-50 px-2 rounded-lg transition-colors">
                                                <div className="min-w-0">
                                                    <div className="text-sm text-slate-800 font-bold">{action.title}</div>
                                                    <div className="text-xs text-[var(--text-muted)]">{action.reason}</div>
                                                </div>
                                                <ChevronRight className="w-4 h-4 text-slate-300 flex-shrink-0" />
                                            </Link>
                                            {(DISMISSIBLE as readonly string[]).includes(action.id) && (
                                                <button type="button" aria-label={`不再提示：${action.title}`} title="30 天内不再提示"
                                                    onClick={() => dismissTip(action.id)}
                                                    className="shrink-0 rounded-lg px-2 py-1 text-[11px] text-[var(--text-muted)] hover:bg-slate-100 hover:text-slate-600">
                                                    不再提示
                                                </button>
                                            )}
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                                </>),
                                stationAlerts: (<>
                        {data.stationAlerts.length > 0 && (
                            <div className="ei-panel border-rose-200">
                                <div className="flex items-center gap-2 font-bold text-[var(--ink)] mb-2"><Bell className="w-4 h-4 text-rose-500" />电站告警</div>
                                {data.stationAlerts.map(s => (
                                    <div key={s.id} className="flex justify-between py-1 text-sm">
                                        <span className="text-slate-700">{s.name}</span>
                                        <span className={s.status === 'fault' ? 'text-rose-600 font-bold' : 'text-amber-600 font-bold'}>{s.status === 'fault' ? '故障' : '告警'}</span>
                                    </div>
                                ))}
                            </div>
                        )}
                                </>),
                                projects: (<>
                        <div className="ei-panel">
                            <div className="flex items-center justify-between mb-2">
                                <span className="font-bold text-[var(--ink)]">{recentWorkTitle(data.recentProjects)}</span>
                                <Link href="/projects" className="text-xs text-green-800 font-bold flex items-center gap-0.5">全部<ChevronRight className="w-3 h-3" /></Link>
                            </div>
                            {data.recentProjects.length === 0 ? (
                                <EmptyState
                                    title="还没有项目"
                                    detail={RECENT_WORK_EMPTY}
                                    imageSrc="/images/energy_empty_dashboard_projects.jpg"
                                    actionHref="/calculator/solar"
                                    actionLabel="去做一次测算"
                                />
                            ) : data.recentProjects.map(p => (
                                <Link key={p.id} href={p.href || `/projects/${p.id}`} className="flex items-center justify-between py-2 text-sm hover:bg-slate-50 -mx-2 px-2 rounded-lg">
                                    <span className="text-slate-800 font-medium">{p.name}</span>
                                    <span className="text-xs text-[var(--text-muted)]">{recentWorkDetail(p)}</span>
                                </Link>
                            ))}
                        </div>
                                </>),
                                usage: (<>
                        {data.usage.length > 0 && (
                            <div className="ei-panel">
                                <div className="flex items-center gap-2 font-bold text-[var(--ink)] mb-2"><Gauge className="w-4 h-4 text-green-600" />今日额度</div>
                                {data.usage.map(u => (
                                    <div key={u.type} className="flex justify-between py-1 text-sm">
                                        <span className="text-slate-600">{u.type}</span>
                                        <span className={cn('tabular-nums font-bold', u.used >= u.limit ? 'text-rose-600' : 'text-slate-800')}>{u.used} / {u.limit}</span>
                                    </div>
                                ))}
                            </div>
                        )}
                                </>),
                                tariff: p?.tariff ? <TariffCard key="tariff" tariff={p.tariff} provinceSource={p.provinceSource} /> : null,
                                policies: p?.personalized ? <PolicyCard key="policies" p={p} /> : null,
                            };
                            const order: ModuleId[] = p?.moduleOrder ?? ['nextActions', 'stationAlerts', 'projects', 'usage'];
                            return <>
                                {order.map(id => <div key={id} data-module={id} className="empty:hidden">{modules[id]}</div>)}
                                {p && <PersonalizationNote p={p} />}
                            </>;
                        })()}
                    </>
                )}

            </div>
        </PageShell>
    );
}

export default function DashboardPage() {
    return (
        <Suspense fallback={
            <div className="min-h-screen bg-gradient-to-br from-slate-50 to-green-50 flex items-center justify-center">
                <div className="animate-spin w-8 h-8 border-4 border-green-500 border-t-transparent rounded-full" />
            </div>
        }>
            <DashboardContent />
        </Suspense>
    );
}
