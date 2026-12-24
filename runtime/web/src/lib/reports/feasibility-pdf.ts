import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { Document, Font, Page, StyleSheet, Text, renderToBuffer } from '@react-pdf/renderer';
import { createElement } from 'react';
import { buildFeasibilityDraft, type FeasibilityDraftInput } from '@/lib/reports/feasibility-draft';

const FONT_PATH = join(process.cwd(), '../backend/app/assets/fonts/NotoSansSC-Regular-subset.ttf');

function ensureFont() {
    try {
        Font.register({ family: 'NotoSansSC', src: FONT_PATH });
        return 'NotoSansSC';
    } catch {
        return 'Helvetica';
    }
}

export async function feasibilityPdf(input: FeasibilityDraftInput): Promise<Buffer> {
    const draft = buildFeasibilityDraft(input);
    const family = ensureFont();
    const styles = StyleSheet.create({
        page: { padding: 36, fontFamily: family, fontSize: 11, lineHeight: 1.6 },
        title: { fontSize: 18, marginBottom: 12 },
        warn: { color: '#9a3412', marginBottom: 10 },
        line: { marginBottom: 4 },
    });
    const doc = createElement(Document, null,
        createElement(Page, { size: 'A4', style: styles.page },
            createElement(Text, { style: styles.title }, draft.title),
            createElement(Text, { style: styles.warn }, draft.disclaimer),
            ...draft.rows.map((row, index) => createElement(Text, { key: String(index), style: styles.line }, `${row[0]}：${row[1]}`)),
            createElement(Text, { style: styles.warn }, draft.disclaimer),
        ),
    );
    const buffer = await renderToBuffer(doc);
    return Buffer.from(buffer);
}

export function feasibilityFontAvailable() {
    try {
        readFileSync(FONT_PATH);
        return true;
    } catch {
        return false;
    }
}
