import { OFFICE_DISCLAIMER, officeTable } from './office-table';

describe('办公导出只保留调用方的行', () => {
    it('空表只有标题和说明，不补数字', () => {
        const table = officeTable('  ', null);
        expect(table).toEqual([['新能源智库', '新能源智库'], ['说明', OFFICE_DISCLAIMER]]);
        expect(JSON.stringify(table)).not.toMatch(/\d|%|已核验|已审核/);
    });

    it('调用方的行原样保留，不另加一行', () => {
        const table = officeTable('测算', [['装机', '由用户填写']]);
        expect(table).toHaveLength(3);
        expect(table[2]).toEqual(['装机', '由用户填写']);
    });
});
