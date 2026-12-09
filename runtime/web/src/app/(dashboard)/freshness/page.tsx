import { FreshnessBoard } from '@/components/ops/FreshnessBoard';
import { PageShell } from '@/components/layout/PageShell';
import { uncheckedFreshnessRows } from '@/lib/policy/policy-search-path';

export default function FreshnessPage() {
    const rows = uncheckedFreshnessRows();
    return (
        <PageShell
            sample
            summary="这里汇总电价、政策和排放因子是否还在有效期内。没有检查记录时不写达标。"
            facts={rows.map((row) => ({ label: row.name, value: row.status }))}
            aside={<p className="rounded-xl border border-[var(--line)] p-3 text-sm leading-6">告警只在企业微信密钥齐全时发出。没有密钥就只写本地记录。</p>}
        >
            <FreshnessBoard rows={rows} />
        </PageShell>
    );
}
