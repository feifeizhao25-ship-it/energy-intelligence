/** 常见工程区间。不是某一标准的条款，也不是把超界结果改写进区间。 */
export const USUAL_PR_LOW = 0.7;
export const USUAL_PR_HIGH = 0.9;

export function performanceRatioSentence(pr: unknown): string {
    if (typeof pr !== 'number' || !Number.isFinite(pr) || pr <= 0) {
        return '系统性能比（PR）无法按本次输入计算';
    }
    const shown = `${(pr * 100).toFixed(1)}%`;
    if (pr < USUAL_PR_LOW || pr > USUAL_PR_HIGH) {
        return `系统性能比（PR）${shown}，超出常见的 70%–90% 区间，按本次输入原样列出`;
    }
    return `系统性能比（PR）：${shown}`;
}
