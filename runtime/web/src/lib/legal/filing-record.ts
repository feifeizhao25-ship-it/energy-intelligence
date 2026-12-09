export const FILING_UNCONFIGURED = '备案号未配置。'

export function filingRecordLabel(value: string | undefined | null): string {
    const text = (value ?? '').trim()
    if (!text) return FILING_UNCONFIGURED
    return `备案号：${text}`
}
