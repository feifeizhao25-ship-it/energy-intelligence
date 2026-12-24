import { existsSync } from 'node:fs';

export interface PolicyChangeItem {
    sourceId: string;
    title: string;
    publishedAt: string;
    effectiveDate: string | null;
    sourceUrl: string;
    sourceUrlNote: string;
    diff: {
        changed: boolean;
        summary: string;
        added: Array<{ key: string; body: string }>;
        removed: Array<{ key: string; body: string }>;
        modified: Array<{ key: string; before: string; after: string }>;
    };
}

const TECH_KEYWORDS: Record<string, string[]> = {
    光伏: ['光伏', '太阳能', '分布式光伏'],
    储能: ['储能', '新型储能'],
    风电: ['风电', '风力发电', '风电场'],
    电价政策: ['电价', '分时', '机制电价', '峰谷'],
};

const CLAUSE_HEAD = /(第[一二三四五六七八九十百零〇两\d]+条|(?<![（(\d])[一二三四五六七八九十]{1,3}、|[（(][一二三四五六七八九十\d]{1,3}[）)]|(?<![\d.])\d{1,2}[、.．](?=[^\d]))/g;

export function splitClauses(text: string): Array<{ key: string; body: string }> {
    const normalized = (text || '').replace(/\s+/g, ' ').trim();
    if (!normalized) return [];
    const marks = [...normalized.matchAll(CLAUSE_HEAD)];
    if (!marks.length) return [{ key: '正文', body: normalized }];
    const out: Array<{ key: string; body: string }> = [];
    if ((marks[0].index || 0) > 0) out.push({ key: '前言', body: normalized.slice(0, marks[0].index).trim() });
    marks.forEach((mark, index) => {
        const start = (mark.index || 0) + mark[0].length;
        const end = index + 1 < marks.length ? (marks[index + 1].index || normalized.length) : normalized.length;
        out.push({ key: mark[0], body: normalized.slice(start, end).trim() });
    });
    return out;
}

export function diffClauses(previous: string, current: string) {
    const oldMap = new Map(splitClauses(previous).map((item) => [item.key, item.body]));
    const newMap = new Map(splitClauses(current).map((item) => [item.key, item.body]));
    const added = [...newMap.entries()].filter(([key]) => !oldMap.has(key)).map(([key, body]) => ({ key, body }));
    const removed = [...oldMap.entries()].filter(([key]) => !newMap.has(key)).map(([key, body]) => ({ key, body }));
    const modified = [...newMap.entries()]
        .filter(([key, body]) => oldMap.has(key) && oldMap.get(key) !== body)
        .map(([key, after]) => ({ key, before: oldMap.get(key) || '', after }));
    return {
        changed: Boolean(added.length || removed.length || modified.length),
        added,
        removed,
        modified,
        summary: `新增${added.length}条，删除${removed.length}条，修改${modified.length}条`,
    };
}

function matches(body: string, province: string, tech: string, topic: string) {
    if (province && !body.includes(province) && !body.includes('全国')) return false;
    if (tech && !(TECH_KEYWORDS[tech] || [tech]).some((word) => body.includes(word))) return false;
    if (topic && !TECH_KEYWORDS[topic] && !body.includes(topic)) return false;
    return true;
}

/** 只读取已发布快照。没有库或没有前后正文时返回空列表，不编造发文。 */
export function listPublishedChanges(filters: Array<{ province: string; tech?: string; topic?: string }>): PolicyChangeItem[] {
    const dbPath = process.env.NENGJIAN_POLICY_DB || '/var/lib/nengjian/policy.sqlite';
    if (!existsSync(dbPath) || filters.length === 0) return [];
    try {
        const sqlite = require('node:sqlite') as {
            DatabaseSync: new (path: string) => {
                prepare: (sql: string) => { all: (...args: unknown[]) => Array<Record<string, string>> };
                close: () => void;
            };
        };
        const db = new sqlite.DatabaseSync(dbPath);
        const sources = db.prepare("SELECT DISTINCT source_id FROM policy_snapshots WHERE status = 'published'").all();
        const out: PolicyChangeItem[] = [];
        const seen = new Set<string>();
        for (const source of sources) {
            const rows = db.prepare("SELECT body, created_at, content_sha256 FROM policy_snapshots WHERE source_id = ? AND status = 'published' ORDER BY id DESC LIMIT 2").all(source.source_id);
            if (rows.length < 2 || rows[0].content_sha256 === rows[1].content_sha256) continue;
            const hit = filters.some((filter) => matches(rows[0].body, filter.province, filter.tech || '', filter.topic || ''));
            if (!hit || seen.has(source.source_id)) continue;
            const diff = diffClauses(rows[1].body, rows[0].body);
            if (!diff.changed) continue;
            seen.add(source.source_id);
            out.push({
                sourceId: source.source_id,
                title: source.source_id,
                publishedAt: rows[0].created_at,
                effectiveDate: null,
                sourceUrl: '',
                sourceUrlNote: '官方原文链接暂未入库',
                diff,
            });
        }
        db.close();
        return out;
    } catch {
        return [];
    }
}
