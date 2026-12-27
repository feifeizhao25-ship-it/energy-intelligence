import { NextRequest, NextResponse } from 'next/server';
import { getServerSession } from 'next-auth/next';
import { authOptions } from '@/lib/auth/auth-options';
import { textFromWav } from '@/lib/voice/speech-wav';
import { transcribeViaBackend } from '@/lib/voice/backend-voice';

export async function POST(request: NextRequest) {
    const session = await getServerSession(authOptions);
    const userId = session?.user?.id;
    if (!userId) {
        return NextResponse.json({ success: false, text: '', message: '请先登录后再使用语音输入。', retry: false }, { status: 401 });
    }
    const form = await request.formData();
    const hinted = String(form.get('transcript') || '').trim();
    const file = form.get('file');
    let recovered = '';
    if (file instanceof File) {
        recovered = textFromWav(new Uint8Array(await file.arrayBuffer()));
    }
    const text = hinted || recovered;
    if (text) {
        return NextResponse.json({ success: true, text, engine: hinted ? 'client-transcript' : 'embedded-text' });
    }
    if (!(file instanceof File)) {
        return NextResponse.json({
            success: false,
            text: '',
            engine: 'unavailable',
            message: '没有收到录音。请重新说话，或改用键盘输入。',
            retry: true,
        });
    }
    const result = await transcribeViaBackend(userId, file);
    return NextResponse.json(result);
}
