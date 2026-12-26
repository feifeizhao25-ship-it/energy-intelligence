import { NextResponse } from 'next/server';
import { getServerSession } from 'next-auth';
import { authOptions } from '@/lib/auth/auth-options';
import { consumeQuota } from '@/lib/audit/quota';
import { prisma } from '@/lib/prisma';
import { effectivePlan } from '@/lib/auth/token-refresh';
import { EXPORT_FORMATS } from '@/lib/membership/plans';
import { gazetteBuffer } from '@/lib/reports/ooxml-zip';
import { feasibilityDocx } from '@/lib/reports/feasibility-draft';
import { feasibilityPdf } from '@/lib/reports/feasibility-pdf';
import { buildOfficeSlides, buildOfficeWorkbook, snapshotFromBody } from '@/lib/reports/office-finance';

export async function POST(req: Request) {
    const session = await getServerSession(authOptions);
    if (!session?.user?.id) return NextResponse.json({ error: 'UNAUTHORIZED', message: '请先登录后再导出报告' }, { status: 401 });
    const body = await req.json().catch(() => null);
    const format = body?.format;
    const template = body?.template === 'feasibility' ? 'feasibility' : 'office';
    const label = format === 'xlsx' ? 'Excel' : format === 'pptx' ? 'PPT' : format === 'docx' ? 'Word' : format === 'pdf' ? 'PDF' : '';
    if (!label) return NextResponse.json({ error: 'UNSUPPORTED_FORMAT', message: '请选择 Excel、PPT、Word 或 PDF' }, { status: 400 });
    const user = await prisma.user.findUnique({ where: { id: session.user.id }, select: { plan: true, planExpireAt: true } });
    const plan = effectivePlan(user?.plan, user?.planExpireAt) as keyof typeof EXPORT_FORMATS;
    const allowed = (EXPORT_FORMATS[plan] ?? []) as readonly string[];
    if (!allowed.includes(label)) {
        return NextResponse.json({ error: 'FORMAT_NOT_INCLUDED', message: `当前套餐不含 ${label} 导出` }, { status: 403 });
    }
    const quota = await consumeQuota(session.user.id, 'EXPORTS');
    if (!quota.success) {
        return NextResponse.json({ error: 'EXPORT_QUOTA_EXCEEDED', message: '本月报告导出额度已用尽' }, { status: quota.usage.exceeded ? 429 : 503 });
    }
    const rows = Array.isArray(body.rows) ? body.rows.filter((row: unknown) => Array.isArray(row)).map((row: unknown[]) => row.map((cell) => String(cell ?? ''))) : [];
    const title = typeof body.title === 'string' && body.title.trim() ? body.title.trim() : '新能源智库';
    let file: Buffer;
    if (template === 'feasibility') {
        const draftInput = {
            name: body.project?.name || title,
            projectType: body.project?.projectType,
            province: body.project?.province,
            lat: body.project?.lat,
            lng: body.project?.lng,
            capacity: body.project?.capacity,
            electricityPrice: body.project?.electricityPrice,
            capex: body.project?.capex,
            metrics: body.project?.metrics || {},
        };
        file = format === 'pdf' ? await feasibilityPdf(draftInput) : feasibilityDocx(draftInput);
    } else if (format === 'xlsx') {
        try {
            file = buildOfficeWorkbook(snapshotFromBody(body || {}, title));
        } catch {
            return NextResponse.json({ error: 'EXPORT_BLOCKED', message: '导出没有完成' }, { status: 422 });
        }
    } else if (format === 'docx') {
        file = gazetteBuffer(title, rows);
    } else if (format === 'pptx') {
        try {
            file = buildOfficeSlides(snapshotFromBody(body || {}, title));
        } catch {
            return NextResponse.json({ error: 'EXPORT_BLOCKED', message: '导出没有完成' }, { status: 422 });
        }
    } else {
        return NextResponse.json({ error: 'UNSUPPORTED_FORMAT', message: '普通导出请选择 Excel、PPT 或 Word；可研初稿请选择 Word 或 PDF' }, { status: 400 });
    }
    const filename = template === 'feasibility'
        ? (format === 'pdf' ? 'feasibility-draft.pdf' : 'feasibility-draft.docx')
        : format === 'xlsx' ? 'nengjian.xlsx' : format === 'docx' ? 'nengjian.docx' : 'nengjian.pptx';
    const type = format === 'xlsx'
        ? 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        : format === 'docx'
            ? 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
            : format === 'pdf'
                ? 'application/pdf'
                : 'application/vnd.openxmlformats-officedocument.presentationml.presentation';
    return new NextResponse(new Uint8Array(file), {
        headers: {
            'Content-Type': type,
            'Content-Disposition': `attachment; filename="${filename}"`,
            'Cache-Control': 'private, no-store',
        },
    });
}
