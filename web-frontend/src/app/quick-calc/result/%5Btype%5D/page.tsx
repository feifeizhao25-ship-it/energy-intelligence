'use client';

import { useRouter } from 'next/navigation';
import { NO_SAVED_RETURNS } from '@/lib/saved-returns';

export default function ResultPage() {
    const router = useRouter();
    return (
        <div className="min-h-screen bg-slate-50 px-4 pt-20 pb-12">
            <div className="mx-auto max-w-3xl">
                <button type="button" onClick={() => router.back()} className="text-slate-500 hover:text-slate-900">
                    返回
                </button>
                <h1 className="mt-6 text-3xl font-black text-slate-900">测算结果</h1>
                <p className="mt-4 text-slate-600">{NO_SAVED_RETURNS}</p>
            </div>
        </div>
    );
}
