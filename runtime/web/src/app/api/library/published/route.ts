import { NextResponse } from 'next/server';
import { publishedCnEntries, pendingCnEntries } from '@/lib/library/cn-library';

export async function GET() {
  const entries = publishedCnEntries();
  const pending = pendingCnEntries().length;
  const notice = entries.length === 0 && pending > 0
    ? `资料库有 ${pending} 条待审核，列表里不显示，所以可见条数是 0。这不是库是空的。`
    : null;
  return NextResponse.json({ entries, count: entries.length, pending, notice });
}
