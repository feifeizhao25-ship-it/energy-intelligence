import 'server-only';

import { existsSync, readFileSync, readdirSync } from 'fs';
import path from 'path';

export interface CnLibraryEntry {
  id: string;
  title: string;
  summary: string;
  category?: string;
  tags?: string[];
  review_status?: string;
  publish_date?: string;
  retrieved_at?: string;
  source?: { title?: string; publisher?: string; url?: string; doc_no?: string };
  origin?: 'document' | 'staged';
}

function libraryDir(): string | null {
  const candidates = [
    path.resolve(process.cwd(), '../backend/app/library/data'),
    path.resolve(process.cwd(), 'runtime/backend/app/library/data'),
  ];
  return candidates.find((candidate) => existsSync(candidate)) ?? null;
}

function readJson(file: string): { entries?: CnLibraryEntry[] } {
  return JSON.parse(readFileSync(file, 'utf8')) as { entries?: CnLibraryEntry[] };
}

export function loadCnLibraryDocument(): CnLibraryEntry[] {
  const dir = libraryDir();
  if (!dir) return [];
  const live = path.resolve(process.env.ENERGY_LIBRARY_DIR || '', 'reference_entries_cn.json');
  const bundled = path.join(dir, 'entries_cn_v1.json');
  const file = process.env.ENERGY_LIBRARY_DIR && existsSync(live) ? live : bundled;
  if (!existsSync(file)) return [];
  return readJson(file).entries ?? [];
}

export function loadCnStagedEntries(): CnLibraryEntry[] {
  const dir = libraryDir();
  if (!dir) return [];
  const files = readdirSync(dir).filter((name) => name.startsWith('staged_entries_cn_') && name.endsWith('.json'));
  const seen = new Set<string>();
  const out: CnLibraryEntry[] = [];
  for (const name of files.sort()) {
    for (const entry of readJson(path.join(dir, name)).entries ?? []) {
      if (seen.has(entry.id)) continue;
      seen.add(entry.id);
      out.push({ ...entry, origin: 'staged', review_status: entry.review_status || '待审核' });
    }
  }
  return out;
}

export function publishedCnEntries(): CnLibraryEntry[] {
  return loadCnLibraryDocument().filter((entry) => entry.review_status === '已审核');
}

export function pendingCnEntries(): CnLibraryEntry[] {
  const documentIds = new Set(loadCnLibraryDocument().map((e) => e.id));
  const pendingDoc = loadCnLibraryDocument()
    .filter((entry) => (entry.review_status || '待审核') === '待审核')
    .map((entry) => ({ ...entry, origin: 'document' as const }));
  const staged = loadCnStagedEntries().filter((entry) => !documentIds.has(entry.id));
  return [...pendingDoc, ...staged];
}
