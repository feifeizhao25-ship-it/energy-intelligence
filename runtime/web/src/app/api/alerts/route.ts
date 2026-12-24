import { NextRequest, NextResponse } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth/auth-options';
import { prisma } from '@/lib/prisma';
import { tierOf } from '@/lib/entitlements/access';
import { listPublishedChanges } from '@/lib/policy/published-changes';

const TECHS = new Set(['光伏', '储能', '风电', '电价政策']);
const EMPTY_MESSAGE = '暂无新增真实政策变更。可继续管理订阅，系统不会编造发文或红头文件。';

export async function GET() {
    const session = await getServerSession(authOptions);
    if (!session?.user?.id) return NextResponse.json({ error: '请先登录' }, { status: 401 });
    const [subscriptions, notices] = await Promise.all([
        prisma.policyAlertSubscription.findMany({ where: { userId: session.user.id }, orderBy: { createdAt: 'desc' } }),
        prisma.policyAlertNotice.findMany({ where: { userId: session.user.id }, orderBy: { createdAt: 'desc' }, take: 20 }),
    ]);
    const changes = listPublishedChanges(subscriptions.map((row) => ({ province: row.province, tech: row.tech, topic: row.topic })));
    return NextResponse.json({ success: true, data: { subscriptions, notices, changes, emptyMessage: EMPTY_MESSAGE } });
}

export async function POST(req: NextRequest) {
    const session = await getServerSession(authOptions);
    if (!session?.user?.id) return NextResponse.json({ error: '请先登录' }, { status: 401 });
    const user = await prisma.user.findUnique({ where: { id: session.user.id }, select: { plan: true, planExpireAt: true } });
    const level = String(tierOf(user?.plan, user?.planExpireAt)?.capabilities?.policy_alerts || 'none');
    if (level === 'none') return NextResponse.json({ error: '当前套餐不含政策提醒' }, { status: 403 });
    const body = await req.json().catch(() => null);
    const province = String(body?.province || '').trim();
    const tech = String(body?.tech || '').trim();
    const topic = String(body?.topic || tech || '').trim();
    if (!province || province.length > 32) return NextResponse.json({ error: '请填写省份' }, { status: 400 });
    if (tech && !TECHS.has(tech)) return NextResponse.json({ error: '技术方向只支持光伏、储能、风电或电价政策' }, { status: 400 });
    if (level === 'province_topic' && topic.length > 40) return NextResponse.json({ error: '主题过长' }, { status: 400 });
    const subscription = await prisma.policyAlertSubscription.create({
        data: {
            userId: session.user.id,
            province,
            topic,
            tech,
            channelInApp: true,
            channelEmail: Boolean(body?.email),
            channelWecom: Boolean(body?.wecom),
        },
    });
    return NextResponse.json({
        success: true,
        data: {
            subscription,
            matched: 0,
            email: subscription.channelEmail ? '已记录，待邮件通道配置后发送' : '未选邮件',
            wecom: subscription.channelWecom ? '已记录，待企微配置后发送' : '未选企微',
        },
    });
}

export async function DELETE(req: NextRequest) {
    const session = await getServerSession(authOptions);
    if (!session?.user?.id) return NextResponse.json({ error: '请先登录' }, { status: 401 });
    const id = req.nextUrl.searchParams.get('id') || '';
    if (!id) return NextResponse.json({ error: '请提供订阅编号' }, { status: 400 });
    const row = await prisma.policyAlertSubscription.findFirst({ where: { id, userId: session.user.id } });
    if (!row) return NextResponse.json({ error: '提醒不存在或无权访问' }, { status: 404 });
    await prisma.policyAlertSubscription.delete({ where: { id } });
    return NextResponse.json({ success: true, data: { id, deleted: true } });
}
