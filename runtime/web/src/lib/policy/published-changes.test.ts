import { diffClauses, listPublishedChanges, splitClauses } from './published-changes';

describe('政策条款差异', () => {
    it('按条款切开并给出前后差异', () => {
        expect(splitClauses('第一条 旧内容。第二条 保留。').map((item) => item.key)).toEqual(['第一条', '第二条']);
        const diff = diffClauses('第一条 旧内容。第二条 保留。', '第一条 新内容。第二条 保留。第三条 新增。');
        expect(diff.changed).toBe(true);
        expect(diff.modified[0].key).toBe('第一条');
        expect(diff.added[0].key).toBe('第三条');
    });

    it('没有政策库时不编造变更', () => {
        expect(listPublishedChanges([{ province: '江苏', tech: '光伏' }])).toEqual([]);
    });
});
