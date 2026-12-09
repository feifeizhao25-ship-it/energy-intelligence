import { TREE_EQUIVALENT_NOTE } from './tree-equivalent';

describe('植树换算', () => {
    it('没有出处时不给出株数', () => {
        expect(TREE_EQUIVALENT_NOTE).toBe('未配置每棵树的吸收量，不换算株数。');
        expect(TREE_EQUIVALENT_NOTE).not.toMatch(/\d/);
    });
});
