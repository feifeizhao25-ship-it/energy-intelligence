'use client';

import { useEffect, useRef, useState } from 'react';
import { Mic, Square } from 'lucide-react';
import { cn } from '@/lib/utils';
import { MIC_UNSUPPORTED, micFailureMessage, micView } from '@/lib/voice/micStatus';
import { attachLocalFirstRecognition, type LocalFirstSession, type SpeechRecognitionLike } from '@/lib/voice/localFirstSpeech';

interface VoiceInputProps {
  onTranscript: (text: string) => void;
  appearance?: 'fab' | 'toolbar';
  disabled?: boolean;
  className?: string;
}

async function uploadRecording(blob: Blob): Promise<string> {
  const form = new FormData();
  form.set('file', blob, blob.type.includes('wav') ? 'speech.wav' : 'speech.webm');
  const response = await fetch('/api/v1/voice/asr', { method: 'POST', body: form });
  const body = await response.json().catch(() => ({}));
  const text = String(body?.text || '').trim();
  if (text) return text;
  throw new Error(String(body?.message || '语音转写失败。请重试，或改用键盘输入。'));
}

/**
 * 浏览器中文语音输入。优先 Web Speech API（zh-CN）；
 * 不支持或识别失败时改为录音，上传国内后端转写。
 */
export function VoiceInput({ onTranscript, appearance = 'fab', disabled = false, className }: VoiceInputProps) {
  const [isListening, setIsListening] = useState(false);
  const [isRecording, setIsRecording] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recognitionRef = useRef<LocalFirstSession | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<Blob[]>([]);
  const onTranscriptRef = useRef(onTranscript);
  onTranscriptRef.current = onTranscript;

  useEffect(() => {
    const w = window as Window & {
      webkitSpeechRecognition?: new () => SpeechRecognitionLike;
      SpeechRecognition?: new () => SpeechRecognitionLike;
    };
    const Ctor = w.SpeechRecognition || w.webkitSpeechRecognition;
    if (!Ctor) {
      setError(MIC_UNSUPPORTED);
      return;
    }
    const recognition = new Ctor();
    recognition.continuous = false;
    recognition.interimResults = false;
    recognition.lang = 'zh-CN';
    const session = attachLocalFirstRecognition(recognition, {
      onTranscript: (transcript) => {
        onTranscriptRef.current(transcript);
        setIsListening(false);
      },
      onFailure: (code) => {
        const message = micFailureMessage(code);
        if (message) setError(message);
        setIsListening(false);
        if (code === 'network' || code === 'language-not-supported' || code === 'service-not-allowed') {
          void startRecording();
        }
      },
      onIdle: () => setIsListening(false),
    });
    recognitionRef.current = session;
    return () => {
      try { session.stop(); } catch { /* recognizer was already idle */ }
    };
  }, []);

  async function startRecording() {
    if (!navigator.mediaDevices?.getUserMedia) {
      setError('当前浏览器不能录音，请改用键盘输入');
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      chunksRef.current = [];
      recorder.ondataavailable = (event) => {
        if (event.data.size > 0) chunksRef.current.push(event.data);
      };
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        const blob = new Blob(chunksRef.current, { type: recorder.mimeType || 'audio/webm' });
        setIsRecording(false);
        void uploadRecording(blob)
          .then((text) => {
            onTranscriptRef.current(text);
            setError(null);
          })
          .catch((err: unknown) => {
            setError(err instanceof Error ? err.message : '语音转写失败。请重试，或改用键盘输入。');
          });
      };
      recorderRef.current = recorder;
      recorder.start();
      setIsRecording(true);
      setError('正在录音，再点一次结束并转成文字。最长 30 秒。');
      window.setTimeout(() => {
        if (recorderRef.current === recorder && recorder.state === 'recording') recorder.stop();
      }, 30000);
    } catch {
      setError('需要麦克风权限才能把您说的话填进输入框');
    }
  }

  const toggleListening = () => {
    if (disabled) return;
    if (isRecording) {
      recorderRef.current?.stop();
      return;
    }
    const recognition = recognitionRef.current;
    if (!recognition) {
      void startRecording();
      return;
    }
    if (isListening) {
      recognition.stop();
      setIsListening(false);
      return;
    }
    setError(null);
    try {
      setIsListening(recognition.start());
    } catch {
      void startRecording();
    }
  };

  const view = micView(error);
  if (view.hidden) return null;
  const active = isListening || isRecording;
  const label = error ? error : active ? '停止语音' : '语音输入';
  const hint = view.visibleHint && (
    <span role="status" data-testid="voice-mic-hint" className="text-xs text-amber-500 max-w-[14rem] leading-tight">
      {view.visibleHint}
    </span>
  );

  if (appearance === 'toolbar') {
    return (
      <span className="inline-flex items-center gap-1">
      <button
        type="button"
        data-testid="voice-mic"
        onClick={toggleListening}
        disabled={disabled}
        aria-label={label}
        title={label}
        className={cn(
          'p-2 rounded-lg transition-colors disabled:opacity-40',
          active ? 'text-red-400' : (className ?? 'text-text-secondary hover:bg-background-dark hover:text-primary'),
        )}
      >
        {active ? <Square className="w-4 h-4" aria-hidden /> : <Mic className="w-5 h-5" aria-hidden />}
      </button>
      {hint}
      </span>
    );
  }

  return (
    <div className="relative">
      <button
        type="button"
        data-testid="voice-mic"
        onClick={toggleListening}
        disabled={disabled}
        aria-label={label}
        title={label}
        className={cn(
          'p-3 rounded-full transition-all duration-300 disabled:opacity-40',
          active ? 'bg-red-500 text-white shadow-lg shadow-red-500/30' : 'bg-indigo-50 text-indigo-600 hover:bg-indigo-100',
          className,
        )}
      >
        {active ? <Square className="w-5 h-5" aria-hidden /> : <Mic className="w-5 h-5" aria-hidden />}
      </button>
      {active && (
        <span className="absolute -top-8 left-1/2 -translate-x-1/2 text-xs font-bold text-indigo-600 whitespace-nowrap bg-white px-2 py-1 rounded shadow-sm border border-indigo-100">
          {isRecording ? '正在录音' : '正在听'}
        </span>
      )}
      {hint && <div className="absolute top-full mt-1 left-1/2 -translate-x-1/2 whitespace-nowrap">{hint}</div>}
    </div>
  );
}
