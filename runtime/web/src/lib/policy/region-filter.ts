type RegionRow = { region?: unknown; province?: unknown };

function regionOf(row: RegionRow): string {
    const value = row.region ?? row.province;
    return typeof value === 'string' ? value.trim() : '';
}

/** 空地区表示全部。只保留地区字段对得上的条目，不补没有地区的政策。 */
export function policiesForRegion<T extends RegionRow>(rows: T[], region: string): T[] {
    const wanted = region.trim();
    if (!wanted || wanted === '全部') return rows;
    return rows.filter((row) => {
        const value = regionOf(row);
        return value === wanted || (value.length > 0 && value.includes(wanted));
    });
}

export function policyRegionOptions(rows: RegionRow[]): string[] {
    return [...new Set(rows.map(regionOf).filter((value) => value.length > 0))].sort();
}
