/** 年费和月费只读权益注册表，不在计划表里再写一份。 */

export function registryAmount(
    tier: { price?: { yearly_cny?: unknown; monthly_cny?: unknown } } | undefined,
    field: 'yearly_cny' | 'monthly_cny',
): number {
    const value = tier?.price?.[field];
    if (typeof value !== 'number') {
        throw new Error('权益注册表缺少价格');
    }
    return value;
}
