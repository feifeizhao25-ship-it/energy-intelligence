/** 网页端把录音/朗读转到国内后端。密钥只留在服务端环境变量里。 */

function backendBase(): string {
  return (process.env.BACKEND_INTERNAL_URL || '').replace(/\/$/, '');
}

function internalHeaders(userId: string): Record<string, string> {
  const token = process.env.NENGJIAN_INTERNAL_TOKEN || '';
  return {
    ...(token ? { 'X-Internal-Token': token } : {}),
    'X-Voice-User': userId,
    'X-App-Market': 'cn',
  };
}

export async function transcribeViaBackend(userId: string, file: File): Promise<Record<string, unknown>> {
  const base = backendBase();
  if (!base) {
    return {
      success: false,
      text: '',
      engine: 'unavailable',
      message: '网页语音转写需要连接国内后端。请改用键盘输入，或稍后重试。',
      retry: true,
    };
  }
  const form = new FormData();
  form.set('file', file, file.name || 'speech.webm');
  const response = await fetch(`${base}/api/v1/voice/internal/asr`, {
    method: 'POST',
    headers: internalHeaders(userId),
    body: form,
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    return {
      success: false,
      text: '',
      engine: 'unavailable',
      message: typeof body.detail === 'string' ? body.detail : '语音转写暂时失败。请改用键盘输入。',
      retry: true,
    };
  }
  return body as Record<string, unknown>;
}

export async function speakViaBackend(userId: string, text: string): Promise<Record<string, unknown>> {
  const base = backendBase();
  if (!base) {
    return {
      success: false,
      engine: 'unavailable',
      message: '云端朗读尚未接通。将改用浏览器本机语音。',
      fallback: 'device',
    };
  }
  const response = await fetch(`${base}/api/v1/voice/internal/tts`, {
    method: 'POST',
    headers: { ...internalHeaders(userId), 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    return {
      success: false,
      engine: 'unavailable',
      message: '云端朗读暂时失败。将改用浏览器本机语音。',
      fallback: 'device',
    };
  }
  return body as Record<string, unknown>;
}
