export const OFFICE_DISCLAIMER = '本文件只汇总调用方提供的数字和假设清单，不承诺回报。';

/** Excel、PPT 和 Word 只放入调用方给的行，不补收益率或收入。 */
export function officeTable(title: string, rows: unknown): string[][] {
    const safe = Array.isArray(rows)
        ? rows.filter((row) => Array.isArray(row)).map((row) => row.map((cell) => String(cell ?? '')))
        : [];
    const name = title.trim() || '新能源智库';
    return [['新能源智库', name], ['说明', OFFICE_DISCLAIMER], ...safe];
}
