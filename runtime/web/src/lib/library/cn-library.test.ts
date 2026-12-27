import { pendingCnEntries, publishedCnEntries } from './cn-library';

describe('国内资料库待审核过滤', () => {
  it('普通用户列表不含待审核条目', () => {
    const published = publishedCnEntries();
    expect(published.every((entry) => entry.review_status === '已审核')).toBe(true);
    expect(published.some((entry) => entry.review_status === '待审核')).toBe(false);
  });

  it('待审核列表包含暂存候选且全部保持待审核', () => {
    const pending = pendingCnEntries();
    expect(pending.length).toBeGreaterThan(0);
    expect(pending.every((entry) => (entry.review_status || '待审核') === '待审核')).toBe(true);
    expect(pending.some((entry) => entry.id === 'en-lib-s18')).toBe(true);
    expect(pending.some((entry) => /绿氢|氢能/.test(`${entry.title}${entry.summary}`))).toBe(true);
  });
});
