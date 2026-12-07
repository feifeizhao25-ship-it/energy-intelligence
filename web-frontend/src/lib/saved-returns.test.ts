import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { NO_SAVED_RETURNS, savedReturnRows } from './saved-returns';

const PAGES = [
    'src/app/my/projects/page.tsx',
    'src/app/quick-calc/compare/page.tsx',
    'src/app/quick-calc/result/%5Btype%5D/page.tsx',
    'src/app/%28dashboard%29/my/projects/page.tsx',
    'src/app/%28dashboard%29/calculator/page.tsx',
];

const INVENTED = /18\.5%|15\.2%|23\.5%|12\.8%|14\.8%|12\.5%|16\.2%|12%\+|10%\+|8\.5%\+|5\.2年|8\.5年|6\.5年|¥ 145/;

describe('未登录不展示编造的收益率', () => {
    it('没有保存的测算时列表为空，说明里也不写数字', () => {
        expect(savedReturnRows()).toEqual([]);
        expect(NO_SAVED_RETURNS).not.toMatch(/\d/);
        expect(NO_SAVED_RETURNS).toContain('不展示收益率');
    });

    it('这些页面不再写死收益率、回收期或收入', () => {
        for (const page of PAGES) {
            const src = readFileSync(join(process.cwd(), page), 'utf8');
            expect(src).toContain('NO_SAVED_RETURNS');
            expect(src).not.toMatch(INVENTED);
        }
    });
});
