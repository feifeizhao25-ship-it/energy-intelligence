import { REFERRAL_REWARD_NOTE, REFERRAL_REWARDS, calculateReward, generateShareText } from './referral';

describe('邀请不承诺未配置的奖励', () => {
    it('天数、折扣和返现都是 0', () => {
        expect(REFERRAL_REWARDS.inviter).toEqual({ proDays: 0, cashback: 0, maxCashback: 0 });
        expect(REFERRAL_REWARDS.invitee).toEqual({ proDays: 0, discount: 0 });
        expect(calculateReward(50, true)).toEqual({ proDays: 0 });
    });

    it('分享文案不写会员天数或赚钱', () => {
        const text = generateShareText('小周', 'NYABCD1234');
        expect(text.description).toContain(REFERRAL_REWARD_NOTE);
        expect(text.description).not.toMatch(/\d+\s*天|赚多少|折扣\s*\d|返现\s*\d/);
        expect(text.description).toContain('NYABCD1234');
    });
});
