import { performanceRatioSentence } from './performance-ratio-text';

describe('系统性能比口径', () => {
    it('算不出来时不写成 0%', () => {
        expect(performanceRatioSentence(0)).toBe('系统性能比（PR）无法按本次输入计算');
        expect(performanceRatioSentence(null)).toBe('系统性能比（PR）无法按本次输入计算');
    });

    it('区间内原样显示，区间外不改写', () => {
        expect(performanceRatioSentence(0.8)).toBe('系统性能比（PR）：80.0%');
        const outside = performanceRatioSentence(0.95);
        expect(outside).toContain('95.0%');
        expect(outside).toContain('超出常见的 70%–90% 区间');
        expect(outside).not.toContain('80.0%');
    });
});
