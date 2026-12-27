'use client';

import { AiMarkdown } from '@/components/ai/AiMarkdown';
import React, { useState, useRef, useEffect } from 'react';
import { cn } from '@/lib/utils';
import { useSession } from 'next-auth/react';
import { Sparkles, Paperclip, Copy, RefreshCw, AlertCircle } from 'lucide-react';
import { VoiceInput } from '@/components/input/VoiceInput';
import { BubbleSpeaker } from '@/components/ai/BubbleSpeaker';
import { spokenAnswerText } from '@/lib/voice/playback';
import { AssistantComposerButton } from '@/components/assistant/AssistantComposerButton';
import { AigcLabel } from '@/components/ui/AigcLabel';
import { buildAnswerDateLine } from '@/lib/ai/answer-date-line';
import { VerificationBadge } from '@/components/evidence/VerificationBadge';
import type { EvidenceVerification } from '@/lib/evidence/verification';
import { citationText, dateLines } from '@/lib/assistant/citation-text';
import { ASSISTANT_UNREACHABLE_ZH, visibleAssistantError } from '@/lib/assistant/chat-failure';
import { applyAssistantStreamEvent, runAssistantRequest, settleAssistantMessages } from '@/lib/assistant/live-turn';
import type { StoredSource } from '@/lib/assistant/answer-store';
import { HeroBanner } from '@/components/ui/HeroBanner';

interface Message {
    id: string;
    role: 'user' | 'assistant';
    content: string;
    timestamp: Date;
    isStreaming?: boolean;
    model?: string;
    question?: string;
    verification?: EvidenceVerification;
    sources?: StoredSource[];
    answerId?: string | null;
    standIn?: boolean;
    synthetic?: boolean;
    downloads?: { pdf: boolean; docx: boolean };
    exportError?: string;
}

const quickPrompts = [
    { icon: '', text: '分析我的光伏项目收益', category: '收益分析' },
    { icon: '', text: '储能系统容量配置建议', category: '系统设计' },
    { icon: '', text: '最新新能源政策解读', category: '政策咨询' },
    { icon: '', text: '对比不同组件的性价比', category: '设备选型' },
];

const knowledgeCards = [
    {
        title: 'LCOE',
        color: 'primary',
        desc: '平准化度电成本（LCOE）。是对项目生命周期内的总成本和总发电量进行折现后的比值。',
    },
    {
        title: '双面组件',
        color: 'purple',
        desc: '利用背面接收地面反射光进行发电的光伏组件。增益幅度取决于反射率和安装方式，这里不写没有出处的百分比。',
    },
    {
        title: '跟踪支架',
        color: 'orange',
        desc: '通过调整组件角度追踪太阳位置，增加直射辐射接收量。提升幅度需按项目测算，这里不写没有出处的百分比。',
    },
];

export default function AssistantPage() {
    const { data: session } = useSession() as any;
    const [messages, setMessages] = useState<Message[]>([
        {
            id: '1',
            role: 'assistant',
            content: '您好！我是新能源智库 AI 专家。\n\n我可以帮您：\n• 光伏/风电/储能项目收益测算\n• 技术方案对比与优化建议\n• 政策解读与补贴咨询\n• 设备选型与性价比分析\n\n请告诉我您的需求，或选择下方快捷问题开始对话。',
            timestamp: new Date(),
        }
    ]);
    const [inputValue, setInputValue] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const messagesEndRef = useRef<HTMLDivElement>(null);
    const abortControllerRef = useRef<AbortController | null>(null);

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    };

    useEffect(() => {
        scrollToBottom();
    }, [messages]);

    useEffect(() => () => abortControllerRef.current?.abort(), []);

    const handleSend = async (text?: string) => {
        const messageText = text || inputValue.trim();
        if (!messageText || isLoading) return;

        const userMessage: Message = {
            id: Date.now().toString(),
            role: 'user',
            content: messageText,
            timestamp: new Date()
        };

        setMessages(prev => [...prev, userMessage]);
        setInputValue('');
        setIsLoading(true);
        setError(null);

        // 创建 AI 消息占位符
        const aiMessageId = (Date.now() + 1).toString();
        const aiMessage: Message = {
            id: aiMessageId,
            role: 'assistant',
            content: '',
            timestamp: new Date(),
            isStreaming: true
        };
        setMessages(prev => [...prev, aiMessage]);

        const controller = new AbortController();
        abortControllerRef.current = controller;
        try {
            const outcome = await runAssistantRequest({
                endpoint: '/api/chat',
                history: [...messages, userMessage].map(m => ({
                    role: m.role,
                    content: m.content
                })),
                question: userMessage.content,
                signal: controller.signal,
                onEvent: (event) => {
                    setMessages(prev => applyAssistantStreamEvent(prev, aiMessageId, event));
                },
            });
            setMessages(prev => settleAssistantMessages(prev, aiMessageId, outcome));
            if (!outcome.aborted && outcome.error) {
                setError(visibleAssistantError(outcome.error || ASSISTANT_UNREACHABLE_ZH));
            }
        } finally {
            setIsLoading(false);
            abortControllerRef.current = null;
        }
    };

    const handleCopy = (message: Message) => {
        const text = citationText(message.content, message.sources || []);
        navigator.clipboard.writeText(text);
    };

    const handleDownload = async (message: Message, format: 'pdf' | 'docx') => {
        if (!message.answerId) return;
        setMessages(prev => prev.map(item => item.id === message.id ? { ...item, exportError: '' } : item));
        const response = await fetch(`/api/assistant/answers/${message.answerId}/export`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ format }),
        });
        if (!response.ok) {
            const payload = await response.json().catch(() => null);
            const exportError = typeof payload?.message === 'string' && payload.message.trim()
                ? payload.message
                : '导出失败';
            setMessages(prev => prev.map(item => item.id === message.id ? { ...item, exportError } : item));
            return;
        }
        const blob = await response.blob();
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.download = format === 'pdf' ? '回答.pdf' : '回答.docx';
        link.click();
        URL.revokeObjectURL(url);
    };

    const handleRegenerate = () => {
        if (messages.length >= 2) {
            const lastUserMessage = [...messages].reverse().find(m => m.role === 'user');
            if (lastUserMessage) {
                setMessages(prev => prev.slice(0, -1));
                handleSend(lastUserMessage.content);
            }
        }
    };

    return (
        <div className="ei-assistant-frame flex min-h-0 overflow-hidden bg-background-dark text-white">
            {/* Left Sidebar: History & Attachments */}
            <aside aria-label="最近对话" className="w-80 bg-surface-dark border-r border-border-dark flex-col shrink-0 overflow-hidden hidden md:flex">
                {/* Upload Area */}
                <div className="p-4 border-b border-border-dark">
                    <div className="rounded-xl bg-background-dark border border-dashed border-border-dark p-4 group hover:border-primary/50 transition-colors cursor-pointer">
                        <div className="flex flex-col items-center gap-3 text-center">
                            <div className="w-10 h-10 rounded-full bg-surface-dark flex items-center justify-center group-hover:bg-primary/20 transition-colors">
                                <Paperclip className="w-5 h-5 text-text-secondary group-hover:text-primary" />
                            </div>
                            <div>
                                <p className="text-sm font-bold text-white">上传文件</p>
                                <p className="text-xs text-white/70">还没有对话时，从下面的问题开始。不会编造未收录的数字。</p>
                                <p className="text-xs text-text-secondary mt-1">支持 PDF / Excel / 图片</p>
                            </div>
                        </div>
                    </div>
                </div>

                {/* History List */}
                <div className="flex-1 overflow-y-auto p-4">
                    <div className="flex items-center justify-between mb-3">
                        <p className="text-xs font-medium text-text-secondary uppercase tracking-wider">最近对话</p>
                    </div>
                    <div className="space-y-2">
                        <div className="p-3 rounded-lg bg-primary/10 border border-primary/30">
                            <p className="text-sm font-medium text-white truncate">当前对话</p>
                            <p className="text-xs text-text-secondary mt-1">刚刚</p>
                        </div>
                    </div>
                </div>
            </aside>

            {/* Main Chat Interface */}
            <div className="flex-1 flex flex-col bg-background-dark relative min-w-0">
                {/* Header */}
                <div className="border-b border-border-dark px-6 py-4 bg-surface-dark/50 backdrop-blur">
                    <div className="flex items-center justify-between">
                        <div className="flex items-center gap-3">
                            <div className="w-10 h-10 rounded-lg bg-primary/20 flex items-center justify-center">
                                <Sparkles className="w-5 h-5 text-primary" />
                            </div>
                            <div>
                                <h1 className="text-lg font-bold text-white">AI 能源专家</h1>
                                <p className="text-xs text-text-secondary">专业的新能源项目分析助手</p>
                            </div>
                        </div>
                        <div className="flex gap-2">
                            <button type="button" className="rounded-lg border border-border-dark px-3 py-2 text-xs" onClick={() => fetch('/api/feedback', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ kind: 'helpful', text: '有帮助' }) })}>有帮助</button>
                            <button type="button" className="rounded-lg border border-border-dark px-3 py-2 text-xs" onClick={() => fetch('/api/feedback', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ kind: 'not_helpful', text: '没帮助' }) })}>没帮助</button>
                        </div>
                    </div>
                </div>

                {/* Chat Messages */}
                <div className="flex-1 overflow-y-auto p-6 space-y-6 pb-32">
                    {messages.length === 1 && (
                        <div className="max-w-3xl mx-auto">
                            <div className="mb-6">
                                <HeroBanner
                                    src="/images/energy_ai_assistant.jpg"
                                    alt="AI 能源专家对话主视觉"
                                    caption="还没有历史对话时，可以从下面的快捷问题开始。"
                                />
                            </div>
                            <div className="grid grid-cols-2 gap-3 mb-8">
                                {quickPrompts.map((prompt, i) => (
                                    <button
                                        key={i}
                                        onClick={() => handleSend(prompt.text)}
                                        className="p-4 rounded-2xl bg-surface-dark border border-border-dark hover:border-primary/50 text-left transition-all group"
                                    >
                                        {prompt.icon ? <div className="text-2xl mb-2">{prompt.icon}</div> : null}
                                        <p className="text-sm font-medium text-white group-hover:text-primary transition-colors">{prompt.text}</p>
                                        <p className="text-xs text-text-secondary mt-1">{prompt.category}</p>
                                    </button>
                                ))}
                            </div>
                        </div>
                    )}

                    {messages.map((msg) => (
                        <div key={msg.id} className={cn("flex gap-4 max-w-4xl", msg.role === 'user' ? "ml-auto" : "mr-auto")}>
                            {/* Avatar */}
                            <div className={cn(
                                "w-10 h-10 rounded-lg flex items-center justify-center shrink-0",
                                msg.role === 'user'
                                    ? "bg-primary text-white font-bold order-2"
                                    : "bg-surface-dark border border-border-dark text-primary"
                            )}>
                                {msg.role === 'user' ? (
                                    <span>{session?.user?.name?.[0] || '我'}</span>
                                ) : (
                                    <Sparkles className="w-5 h-5" />
                                )}
                            </div>

                            {/* Content */}
                            <div className={cn("flex flex-col gap-2 flex-1", msg.role === 'user' ? "items-end" : "items-start")}>
                                {msg.role === 'assistant' && (
                                    <div className="flex items-center gap-2">
                                        <span className="text-sm font-bold text-white">AI 专家</span>
                                        <AigcLabel compact tone="dark" />
                                    </div>
                                )}
                                <div className={cn(
                                    "p-4 rounded-2xl text-sm leading-relaxed max-w-2xl",
                                    msg.role === 'user' && "whitespace-pre-wrap",
                                    msg.role === 'user'
                                        ? "bg-primary text-white rounded-tr-sm"
                                        : "bg-surface-dark border border-border-dark text-white rounded-tl-sm"
                                )}>
                                    {msg.role === 'user' ? msg.content : <AiMarkdown content={msg.content} />}
                                    {msg.isStreaming && (
                                        <span className="inline-block w-2 h-4 bg-primary ml-1 animate-pulse" />
                                    )}
                                </div>

                                {msg.role === 'assistant' && !msg.isStreaming && <AigcLabel tone="dark" />}
                                {msg.role === 'assistant' && !msg.isStreaming && msg.id !== '1' && (
                                    <div className="flex flex-wrap items-center gap-2"><VerificationBadge verification={msg.verification} /></div>
                                )}
                                {msg.role === 'assistant' && !msg.isStreaming && msg.id !== '1' && (
                                    <p className="text-[11px] text-slate-400" data-testid="answer-date-line">
                                        {buildAnswerDateLine({ content: msg.content, question: msg.question, model: msg.standIn ? '未调用模型' : msg.model, answeredAt: msg.timestamp, sourceDates: (msg.sources || []).map((source) => source.published_at), sourceCount: msg.sources?.length ?? 0 }).text}
                                    </p>
                                )}

                                {msg.role === 'assistant' && !msg.isStreaming && (msg.sources?.length || msg.standIn || msg.answerId) && (
                                    <div className="mt-3 space-y-2 border-t border-border-dark pt-3" data-testid="answer-sources">
                                        {msg.standIn && (
                                            <p className="text-xs text-amber-200" data-testid="stand-in-banner">未调用模型。下面只列资料库命中，不是模型结论。</p>
                                        )}
                                        {msg.synthetic && (
                                            <p className="text-xs font-semibold text-red-300" data-testid="synthetic-banner">合成测试数据。不是国家能源局、税务机关或其他机构的出版物。</p>
                                        )}
                                        {!!msg.sources?.length && (
                                            <ul className="space-y-2">
                                                {msg.sources.map((source, index) => (
                                                    <li key={`${source.title}-${index}`} className="text-xs leading-relaxed break-words text-white/80">
                                                        <span className="font-medium text-white">[{index + 1}] {source.title}</span>
                                                        {source.publisher && <span className="block">发布机构：{source.publisher}</span>}
                                                        {source.issuer && source.issuer !== source.publisher && <span className="block">发文机关：{source.issuer}</span>}
                                                        {dateLines(source).map((line) => <span key={line} className="block">{line}</span>)}
                                                        {source.url && <a className="block break-all text-primary" href={source.url}>{source.url}</a>}
                                                        {source.locator && <span className="block">定位：{source.locator}</span>}
                                                        {source.excerpt && <span className="block whitespace-pre-wrap">摘录：{source.excerpt}</span>}
                                                        {source.freshness_status === 'current' && <span className="block">时效：现行</span>}
                                                        {source.freshness_status === 'review_recommended' && <span className="block">时效：建议复核</span>}
                                                        {source.freshness_status === 'stale' && <span className="block">时效：已过期</span>}
                                                        {source.note && <span className="block">{source.note}</span>}
                                                    </li>
                                                ))}
                                            </ul>
                                        )}
                                        <div className="flex flex-wrap gap-2">
                                            <button type="button" data-testid="copy-answer" onClick={() => handleCopy(msg)} className="rounded-lg border border-border-dark px-3 py-2 text-xs">复制全文</button>
                                            {msg.answerId && (
                                                <button type="button" data-testid="download-pdf" onClick={() => void handleDownload(msg, 'pdf')} className="rounded-lg border border-border-dark px-3 py-2 text-xs">下载 PDF</button>
                                            )}
                                            {msg.answerId && (
                                                <button type="button" data-testid="download-word" onClick={() => void handleDownload(msg, 'docx')} className="rounded-lg border border-border-dark px-3 py-2 text-xs">下载 Word</button>
                                            )}
                                            {msg.answerId && !msg.downloads?.docx && (
                                                <span className="text-xs text-white/60">当前套餐不含 Word 导出</span>
                                            )}
                                        </div>
                                        {msg.exportError && <p className="text-xs text-red-300" data-testid="download-error">{msg.exportError}</p>}
                                    </div>
                                )}

                                {/* Action Buttons */}
                                {msg.role === 'assistant' && !msg.isStreaming && (
                                    <div className="flex gap-2">
                                        <BubbleSpeaker id={msg.id} text={spokenAnswerText(msg.content, msg.sources?.length || 0)} />
                                        <button
                                            type="button"
                                            aria-label="复制"
                                            onClick={() => handleCopy(msg)}
                                            className="p-2 rounded-lg bg-surface-dark border border-border-dark hover:border-primary/50 transition-colors"
                                        >
                                            <Copy className="w-4 h-4 text-text-secondary" />
                                        </button>
                                        <button
                                            type="button"
                                            aria-label="重新生成"
                                            onClick={handleRegenerate}
                                            className="p-2 rounded-lg bg-surface-dark border border-border-dark hover:border-primary/50 transition-colors"
                                        >
                                            <RefreshCw className="w-4 h-4 text-text-secondary" />
                                        </button>
                                    </div>
                                )}
                            </div>
                        </div>
                    ))}

                    {error && (
                        <div className="max-w-4xl mx-auto p-4 bg-red-500/10 border border-red-500/30 rounded-2xl flex items-center gap-3">
                            <AlertCircle className="w-5 h-5 text-red-400" />
                            <p className="text-sm text-red-300">{error}</p>
                        </div>
                    )}

                    <div ref={messagesEndRef} />
                </div>

                {/* Input Area */}
                <div className="absolute bottom-0 left-0 right-0 p-6 bg-gradient-to-t from-background-dark via-background-dark to-transparent">
                    <div className="max-w-4xl mx-auto">
                        <div className="bg-surface-dark/90 backdrop-blur-md border border-border-dark rounded-2xl p-2 shadow-2xl">
                            <textarea
                                value={inputValue}
                                onChange={(e) => setInputValue(e.target.value)}
                                onKeyDown={(e) => {
                                    if (e.key === 'Enter' && !e.shiftKey) {
                                        e.preventDefault();
                                        handleSend();
                                    }
                                }}
                                className="w-full bg-transparent border-none text-white placeholder-text-secondary focus:ring-0 resize-none py-3 px-4 min-h-[52px] outline-none"
                                placeholder="输入您的问题，或描述分析需求..."
                                rows={1}
                                disabled={isLoading}
                            />
                            <div className="flex items-center justify-between px-2 pb-1">
                                <div className="flex items-center gap-1">
                                    <button type="button" aria-label="添加附件" className="p-2 rounded-lg text-text-secondary hover:bg-background-dark hover:text-primary transition-colors">
                                        <Paperclip className="w-5 h-5" />
                                    </button>
                                    <VoiceInput
                                        appearance="toolbar"
                                        disabled={isLoading}
                                        onTranscript={(text) => {
                                            const heard = text.trim();
                                            if (!heard) return;
                                            setInputValue((prev) => {
                                                const base = prev.trim();
                                                return base ? `${base} ${heard}` : heard;
                                            });
                                        }}
                                    />
                                </div>
                                <AssistantComposerButton
                                    loading={isLoading}
                                    draft={inputValue}
                                    onStop={() => abortControllerRef.current?.abort()}
                                    onSend={() => { void handleSend(); }}
                                />
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            {/* Right Sidebar: Knowledge Graph */}
            <aside aria-label="知识图谱" className="w-80 bg-surface-dark border-l border-border-dark flex-col shrink-0 hidden xl:flex">
                <div className="p-4 border-b border-border-dark">
                    <h2 className="text-white text-base font-bold flex items-center gap-2">
                        <Sparkles className="w-5 h-5 text-primary" />
                        知识图谱
                    </h2>
                    <p className="text-xs text-text-secondary mt-1">实时关联技术概念</p>
                </div>
                <div className="flex-1 overflow-y-auto p-4 space-y-4">
                    {knowledgeCards.map((card, i) => (
                        <div key={i} className="bg-background-dark rounded-xl border border-border-dark p-4 hover:border-primary/30 transition-colors">
                            <div className="flex items-start justify-between mb-2">
                                <div className="flex items-center gap-2">
                                    <div className={cn(
                                        "w-1 h-4 rounded-full",
                                        card.color === 'primary' ? 'bg-primary' :
                                            card.color === 'purple' ? 'bg-purple-500' : 'bg-orange-500'
                                    )} />
                                    <h3 className="text-white font-bold text-sm">{card.title}</h3>
                                </div>
                            </div>
                            <p className="text-xs text-text-secondary leading-relaxed mb-3">
                                {card.desc}
                            </p>
                        </div>
                    ))}
                </div>
            </aside>
        </div>
    );
}
