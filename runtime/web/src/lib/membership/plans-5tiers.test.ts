import registry from '@/lib/entitlements/entitlements.json';
import { EXPORT_FORMATS, PLAN_DETAILS, PLAN_ORDER, PURCHASABLE_PLANS, Plan } from '@/lib/membership/plans';

describe('会员六档锁定价格', () => {
  it('在售档位与月付/年付价格', () => {
    expect(PLAN_ORDER.map((p) => PLAN_DETAILS[p].yearlyPrice)).toEqual([0, 1980, 2980, 3980, 9800, 38000]);
    expect(PLAN_ORDER.map((p) => PLAN_DETAILS[p].monthlyPrice)).toEqual([0, 198, 298, 398, 0, 0]);
    expect(PLAN_ORDER.map((p) => PLAN_DETAILS[p].name)).toEqual(['免费版', '专业版', '运维版', '全能版', '团队版', '企业版']);
    expect(registry.tier_order).toEqual(PLAN_ORDER.map((p) => p.toLowerCase()));
    expect(PURCHASABLE_PLANS).toContain(Plan.MAINTENANCE);
  });
  it('Excel / PPT 只在专业、团队和上限档', () => {
    expect(EXPORT_FORMATS.FREE).not.toEqual(expect.arrayContaining(['Excel', 'PPT']));
    expect(EXPORT_FORMATS.PRO).not.toEqual(expect.arrayContaining(['Excel', 'PPT']));
    expect(EXPORT_FORMATS.FULL).toEqual(expect.arrayContaining(['Excel', 'PPT']));
    expect(EXPORT_FORMATS.TEAM).toEqual(expect.arrayContaining(['Excel', 'PPT']));
    expect(EXPORT_FORMATS.ENTERPRISE).toEqual(expect.arrayContaining(['Excel', 'PPT']));
    expect(EXPORT_FORMATS.ENTERPRISE).not.toContain('White_Label');
    expect(PLAN_DETAILS.FULL.description).toContain('全部功能');
  });
});
