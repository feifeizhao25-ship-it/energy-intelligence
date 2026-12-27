import { NextRequest, NextResponse } from 'next/server';

/** 国内版朗读走 /api/v1/voice/tts 与浏览器本机语音。这里不再返回按字符变化的正弦音。 */
export async function POST(request: NextRequest) {
    const body = await request.json().catch(() => ({}));
    const text = String(body?.text || '').trim();
    if (!text) {
        return NextResponse.json({ success: false, error: { code: 'empty', message: '请提供要朗读的文字。' } }, { status: 400 });
    }
    return NextResponse.json({
        success: false,
        error: {
            code: 'unsupported',
            message: '国内版朗读使用本机语音，不提供正弦音，也不把正弦音当作人声朗读结果。',
        },
    }, { status: 501 });
}
