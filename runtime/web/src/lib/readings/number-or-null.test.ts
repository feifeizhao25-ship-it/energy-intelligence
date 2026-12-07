import { numberOrNull } from './number-or-null';

describe('没有读数时不写成 0', () => {
    it('空值保持为空，明确的 0 仍是 0', () => {
        expect(numberOrNull(null)).toBeNull();
        expect(numberOrNull(undefined)).toBeNull();
        expect(numberOrNull('')).toBeNull();
        expect(numberOrNull('无')).toBeNull();
        expect(numberOrNull(0)).toBe(0);
        expect(numberOrNull('84')).toBe(84);
    });
});
