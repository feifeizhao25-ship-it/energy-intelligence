export const SUPPLEMENT_UNCONNECTED = '自动补充状态未接通。不显示审核人。'
export const SUPPLEMENT_OFF = '自动补充保持关闭。没有写入知识库。没有审核人。'

export type SupplementView = {
    title: string
    note: string
}

function asRecord(value: unknown): Record<string, unknown> | null {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return null
    return value as Record<string, unknown>
}

function hasHan(text: string): boolean {
    return /[\u3400-\u9fff]/.test(text)
}

export function supplementStatusView(payload: unknown): SupplementView {
    const root = asRecord(payload)
    const data = asRecord(root?.data) ?? root
    if (!data || data.automatic !== false || data.written_to_corpus !== false || data.reviewer != null) {
        return { title: '未接通', note: SUPPLEMENT_UNCONNECTED }
    }
    const supplied = typeof data.note === 'string' ? data.note : ''
    const note = supplied && hasHan(supplied) && !supplied.includes('已审核') && !supplied.includes('已核验')
        ? supplied
        : SUPPLEMENT_OFF
    return { title: '关闭', note }
}
