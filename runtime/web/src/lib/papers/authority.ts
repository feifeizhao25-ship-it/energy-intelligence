/** 没有权威来源标记的论文不能当定论。待审核是默认状态，这里不写成已审核。 */
export function isAuthoritativePaper(paper: { authoritative?: boolean; review_status?: string } | null | undefined): boolean {
    if (!paper || paper.authoritative !== true) return false;
    return paper.review_status !== '待审核';
}

export function paperPendingNotice(count: number): string {
    if (count <= 0) return '本次未检索到匹配论文。没有可引用的权威来源，条目待审核。';
    return `检索到 ${count} 条，但没有可引用的权威来源。条目待审核，这里不展开正文。`;
}
