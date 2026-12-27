import { NextRequest, NextResponse } from 'next/server';
import { getServerSession } from 'next-auth/next';
import { authOptions } from '@/lib/auth/auth-options';
import { speakViaBackend } from '@/lib/voice/backend-voice';
import { speakableText } from '@/lib/voice/playback';

export async function POST(request: NextRequest) {
    const session = await getServerSession(authOptions);
    const userId = session?.user?.id;
    if (!userId) {
        return NextResponse.json({ success: false, message: '请先登录后再使用朗读。', fallback: 'device' }, { status: 401 });
    }
    const body = await request.json().catch(() => ({}));
    const text = speakableText(String(body?.text || ''));
    if (!text) {
        return NextResponse.json({ success: false, message: '没有可朗读的文字。', fallback: 'device' }, { status: 400 });
    }
    const result = await speakViaBackend(userId, text);
    return NextResponse.json(result);
}
