import { isAuthoritativePaper, paperPendingNotice } from './authority';

describe('论文权威来源', () => {
    it('缺标记或待审核都不算权威来源', () => {
        expect(isAuthoritativePaper(null)).toBe(false);
        expect(isAuthoritativePaper({ authoritative: false, review_status: '待审核' })).toBe(false);
        expect(isAuthoritativePaper({ authoritative: true, review_status: '待审核' })).toBe(false);
        expect(isAuthoritativePaper({ authoritative: true, review_status: '已收录' })).toBe(true);
    });

    it('空结果说明待审核', () => {
        expect(paperPendingNotice(0)).toContain('待审核');
        expect(paperPendingNotice(3)).toContain('不展开正文');
    });
});
