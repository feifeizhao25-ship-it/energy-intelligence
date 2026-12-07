import { dataAsOfLine } from './data-as-of';

describe('数据截至', () => {
    it('没有日期时不编一个', () => {
        expect(dataAsOfLine([])).toBe('数据截至：来源未标注日期。');
        expect(dataAsOfLine([{ published_at: '' }])).toBe('数据截至：来源未标注日期。');
    });

    it('采用来源上已有的最晚日期', () => {
        expect(dataAsOfLine([{ published_at: '2024-01-02' }, { retrieved_at: '2024-08-09' }])).toBe('数据截至：2024-08-09。');
    });
});
