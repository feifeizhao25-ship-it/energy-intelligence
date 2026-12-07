function finiteNumber(value: unknown): number | null {
    return typeof value === 'number' && Number.isFinite(value) ? value : null;
}

/** 年发电量卡片。没有数字时不写成 0 或 NaN。 */
export function year1WanText(year1Kwh: unknown): string {
    const kwh = finiteNumber(year1Kwh);
    if (kwh === null) return '无法确认';
    return `${(kwh / 10000).toFixed(1)}万`;
}

export function year1Fact(year1Kwh: unknown, how: string): string {
    const kwh = finiteNumber(year1Kwh);
    if (kwh === null) return '年发电量无法确认。';
    return `年发电量 ${Math.round(kwh)} kWh，${how}`;
}

export function hoursText(hours: unknown): string {
    const value = finiteNumber(hours);
    if (value === null) return '未填写';
    return `${Math.round(value)} h`;
}

export function lifetimeWanText(kwh: unknown): string {
    const value = finiteNumber(kwh);
    if (value === null) return '无法确认';
    return `${(value / 10000).toFixed(0)}万 kWh`;
}

/** 只显示结果里带来的折现率。没有这一字段时不写 8%。 */
export function discountRateText(rate: unknown): string {
    const value = finiteNumber(rate);
    if (value === null) return '未填写';
    return `${(value * 100).toFixed(1)}%`;
}

export function capacityText(capacity: unknown, unit: string): string {
    const value = finiteNumber(capacity);
    if (value === null) return `未填写 ${unit}`;
    return `${value} ${unit}`;
}
