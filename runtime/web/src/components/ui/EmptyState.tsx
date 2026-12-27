'use client';

import Image from 'next/image';
import Link from 'next/link';

const PREFERENCE_KEY = 'nengjian-detail-open';

export function emptyNextStep(hasData: boolean): string {
    return hasData ? '' : '下一步：先选择省份，或打开一份已审核的政策原文。';
}

export function rememberDetailOpen(open: boolean) {
    if (typeof window === 'undefined') return;
    window.localStorage.setItem(PREFERENCE_KEY, open ? '1' : '0');
}

export function detailOpenPreference(): boolean {
    if (typeof window === 'undefined') return false;
    return window.localStorage.getItem(PREFERENCE_KEY) === '1';
}

export function EmptyState({
    title,
    detail,
    imageSrc,
    actionHref,
    actionLabel,
}: {
    title: string;
    detail?: string;
    imageSrc?: string;
    actionHref?: string;
    actionLabel?: string;
}) {
    return (
        <div data-testid="empty-state" className="ei-empty text-center">
            {imageSrc ? (
                <Image
                    src={imageSrc}
                    alt=""
                    width={800}
                    height={600}
                    className="mx-auto mb-4 aspect-[4/3] max-h-72 w-full max-w-md rounded-2xl object-cover object-top"
                />
            ) : null}
            <p className="font-semibold text-[var(--ink)]">{title}</p>
            <p className="mt-1 text-sm leading-6 text-[var(--ink-soft)]">{detail || emptyNextStep(false)}</p>
            {actionHref && actionLabel ? (
                <Link
                    href={actionHref}
                    className="mt-4 inline-flex rounded-xl bg-[var(--moss)] px-4 py-2 text-sm font-semibold text-white"
                >
                    {actionLabel}
                </Link>
            ) : null}
        </div>
    );
}
