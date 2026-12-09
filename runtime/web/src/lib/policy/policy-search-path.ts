/** 政策检索的截至日期只来自调用方。没有日期时不附带 asOf。 */
export function policySearchPath(query: string, asOf: string): string {
    const q = `q=${encodeURIComponent(query)}`;
    const date = asOf.trim();
    if (!date) return `/api/policies?${q}`;
    return `/api/policies?${q}&asOf=${encodeURIComponent(date)}`;
}

export const FRESHNESS_UNCHECKED = '未检查';

/** 时效页没有跑过检查，不写达标，也不填截至日期。 */
export function uncheckedFreshnessRows(): { name: string; status: string; asOf: string }[] {
    return [
        { name: '电价', status: FRESHNESS_UNCHECKED, asOf: '' },
        { name: '政策', status: FRESHNESS_UNCHECKED, asOf: '' },
        { name: '因子', status: FRESHNESS_UNCHECKED, asOf: '' },
    ];
}
