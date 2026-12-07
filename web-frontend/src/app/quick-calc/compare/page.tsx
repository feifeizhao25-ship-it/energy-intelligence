'use client';

import React from 'react';
import { useRouter } from 'next/navigation';
import {
    ArrowLeft,
    Zap,
    Download,
    Share2,
    Sparkles,
} from 'lucide-react';
import LocationHeader from '@/components/quick-calc/LocationHeader';
import { cn } from '@/lib/utils';
import { NO_SAVED_RETURNS } from '@/lib/saved-returns';

export default function ComparePage() {
    const router = useRouter();

    const comparisonData: {
        id: string;
        title: string;
        icon: typeof Zap;
        type: string;
        investment: string;
        irr: string;
        payback: string;
        annualIncome: string;
        score: number;
        color: string;
    }[] = [];

    return (
        <div className="min-h-screen bg-slate-50 pt-20 pb-12 px-4">
            <div className="max-w-6xl mx-auto">
                <div className="flex justify-between items-center mb-8">
                    <button
                        onClick={() => router.push('/')}
                        className="flex items-center gap-2 text-slate-500 hover:text-slate-900 transition-colors group"
                    >
                        <ArrowLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
                        返回首页
                    </button>

                    <div className="flex gap-2">
                        <button className="p-3 rounded-2xl bg-white border border-slate-200 text-slate-600 hover:bg-slate-50 transition-colors shadow-sm">
                            <Share2 className="w-5 h-5" />
                        </button>
                        <button className="p-3 rounded-2xl bg-white border border-slate-200 text-slate-600 hover:bg-slate-50 transition-colors shadow-sm">
                            <Download className="w-5 h-5" />
                        </button>
                    </div>
                </div>

                <div className="text-center mb-12 space-y-4">
                    <h1 className="text-4xl font-black text-slate-900">综合对比：哪种方案更适合你？</h1>
                    <p className="text-slate-500 text-lg">基于您当前所在区域的资源与政策环境深度对标</p>
                </div>

                <LocationHeader city="未选择" resourceLevel="未对比" type="compare" />
                <p className="text-center text-slate-600 mb-8">{NO_SAVED_RETURNS}</p>

                <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mb-12">
                    {comparisonData.map((item) => (
                        <div
                            key={item.id}
                            className={cn(
                                "bg-white rounded-[40px] border-2 p-8 transition-all duration-300 hover:shadow-2xl relative overflow-hidden",
                                item.color === 'solar' && "border-solar-100 hover:border-solar-500",
                                item.color === 'wind' && "border-wind-100 hover:border-wind-500",
                                item.color === 'storage' && "border-storage-100 hover:border-storage-500"
                            )}
                        >
                            <div className={cn(
                                "w-16 h-16 rounded-2xl flex items-center justify-center mb-6",
                                item.color === 'solar' && "bg-solar-500 text-white shadow-lg shadow-solar-100",
                                item.color === 'wind' && "bg-wind-500 text-white shadow-lg shadow-wind-100",
                                item.color === 'storage' && "bg-storage-500 text-white shadow-lg shadow-storage-100"
                            )}>
                                <item.icon className="w-8 h-8" />
                            </div>

                            <div className="space-y-6">
                                <div>
                                    <h3 className="text-2xl font-black text-slate-900">{item.title}</h3>
                                    <p className="text-slate-500 font-medium">{item.type}</p>
                                </div>

                                <div className="space-y-4 pt-6 border-t border-slate-50">
                                    <div className="flex justify-between items-center text-sm">
                                        <span className="text-slate-400 font-bold">初始投资</span>
                                        <span className="text-slate-900 font-black">{item.investment}</span>
                                    </div>
                                    <div className="flex justify-between items-center text-sm">
                                        <span className="text-slate-400 font-bold">预期 IRR</span>
                                        <span className={cn(
                                            "font-black",
                                            item.color === 'solar' && "text-solar-600",
                                            item.color === 'wind' && "text-wind-600",
                                            item.color === 'storage' && "text-storage-600"
                                        )}>{item.irr}</span>
                                    </div>
                                    <div className="flex justify-between items-center text-sm">
                                        <span className="text-slate-400 font-bold">回本年限</span>
                                        <span className="text-slate-900 font-black">{item.payback}</span>
                                    </div>
                                    <div className="flex justify-between items-center text-sm">
                                        <span className="text-slate-400 font-bold">主要收益</span>
                                        <span className="text-slate-900 font-black">{item.annualIncome}/年</span>
                                    </div>
                                </div>

                                <div className="pt-6">
                                    <div className="text-xs text-slate-400 font-bold mb-2 uppercase tracking-widest">综合推荐度</div>
                                    <div className="flex gap-1">
                                        {[1, 2, 3, 4, 5].map((star) => (
                                            <div
                                                key={star}
                                                className={cn(
                                                    "w-6 h-1.5 rounded-full",
                                                    star <= item.score
                                                        ? (item.color === 'solar' ? "bg-solar-500" : item.color === 'wind' ? "bg-wind-500" : "bg-storage-500")
                                                        : "bg-slate-100"
                                                )}
                                            />
                                        ))}
                                    </div>
                                </div>
                            </div>
                        </div>
                    ))}
                </div>

                {/* AI 推荐板块 */}
                <div className="bg-slate-900 rounded-[48px] p-8 md:p-16 text-white relative overflow-hidden shadow-2xl">
                    <div className="absolute top-0 right-0 p-12 opacity-10">
                        <Sparkles className="w-64 h-64 text-green-400" />
                    </div>

                    <div className="relative z-10 max-w-3xl">
                        <div className="flex items-center gap-3 mb-8">
                            <div className="bg-green-500 p-2 rounded-xl">
                                <Sparkles className="w-6 h-6 text-white" />
                            </div>
                            <span className="text-sm font-black uppercase tracking-[0.2em] text-green-400">AI 智能推荐方案</span>
                        </div>

                        <h3 className="text-3xl font-black mb-6 leading-tight">没有可对比的方案</h3>
                        <p className="text-slate-300 text-lg">{NO_SAVED_RETURNS}</p>
                    </div>
                </div>
            </div>
        </div>
    );
}
