'use client';

import { useEffect, useRef, useState } from 'react';
import { Square, Volume2 } from 'lucide-react';
import { cn } from '@/lib/utils';
import { browserPlayback, speakableText } from '@/lib/voice/playback';

/** 先请求国内云端朗读；失败时改用浏览器本机中文语音。再次点击停止。 */
export function BubbleSpeaker({
  id,
  text,
  lang = 'zh-CN',
  className,
}: {
  id: string;
  text: string;
  lang?: string;
  className?: string;
}) {
  const spoken = speakableText(text);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const audioRef = useRef<HTMLAudioElement | null>(null);

  useEffect(() => browserPlayback.subscribe(() => {
    if (audioRef.current) return;
    setPlaying(browserPlayback.speakingId === id);
    setError(browserPlayback.lastError?.id === id ? browserPlayback.lastError.message : null);
  }), [id]);

  if (!spoken) return null;
  const label = playing ? '停止朗读' : '朗读';

  function stopAll() {
    audioRef.current?.pause();
    audioRef.current = null;
    browserPlayback.toggle(id, spoken, lang);
    if (browserPlayback.speakingId === id) browserPlayback.toggle(id, spoken, lang);
    setPlaying(false);
  }

  async function toggle() {
    setError(null);
    if (playing) {
      stopAll();
      return;
    }
    try {
      const response = await fetch('/api/v1/voice/tts', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ text: spoken }),
      });
      const body = await response.json().catch(() => ({}));
      const raw = String(body?.audio_base64 || '');
      if (response.ok && body?.success && raw) {
        const audio = new Audio(`data:${body.content_type || 'audio/mpeg'};base64,${raw}`);
        audioRef.current = audio;
        audio.onended = () => {
          audioRef.current = null;
          setPlaying(false);
        };
        await audio.play();
        setPlaying(true);
        return;
      }
    } catch {
      /* 云端失败时改用本机语音 */
    }
    const result = browserPlayback.toggle(id, spoken, lang);
    setPlaying(result === 'playing');
    if (browserPlayback.lastError?.id === id) setError(browserPlayback.lastError.message);
  }

  return (
    <span className="inline-flex items-center gap-2">
    <button
      type="button"
      data-testid="voice-speak"
      aria-label={label}
      title={label}
      onClick={() => void toggle()}
      className={cn(
        'inline-flex items-center justify-center p-2 rounded-lg border transition-colors',
        playing ? 'animate-pulse border-primary/60' : '',
        className ?? 'bg-surface-dark border-border-dark text-text-secondary hover:border-primary/50',
      )}
    >
      {playing ? <Square className="w-4 h-4" aria-hidden /> : <Volume2 className="w-4 h-4" aria-hidden />}
    </button>
    {error && (
      <span role="status" data-testid="voice-speak-error" className="text-xs text-amber-500">
        {error}
      </span>
    )}
    </span>
  );
}
