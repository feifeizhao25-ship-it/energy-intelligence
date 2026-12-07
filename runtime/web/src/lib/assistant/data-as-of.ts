export function dataAsOfLine(sources: Array<{ published_at?: string; publish_date?: string; retrieved_at?: string }> | undefined): string {
    const dates: string[] = [];
    for (const source of sources ?? []) {
        for (const value of [source.published_at, source.publish_date, source.retrieved_at]) {
            if (value && /^\d{4}-\d{2}-\d{2}/.test(value)) dates.push(value.slice(0, 10));
        }
    }
    if (!dates.length) return '数据截至：来源未标注日期。';
    return `数据截至：${dates.sort().at(-1)}。`;
}
