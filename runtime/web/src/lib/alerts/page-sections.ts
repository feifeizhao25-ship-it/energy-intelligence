export const PRICE_ALERT_NOTE = '没有电价提醒数据源，不生成价格告警。'
export const PROJECT_ALERT_EMPTY = '本页没有项目告警。'
export const POLICY_ALERT_EMPTY = '还没有站内提醒。订阅成功后才会出现在这里。'

export type AlertNotice = { id: string; title: string; body: string }

export type AlertSections = {
    notices: AlertNotice[]
    projectAlerts: AlertNotice[]
    projectNote: string
    priceNote: string
}

function asRecord(value: unknown): Record<string, unknown> | null {
    if (!value || typeof value !== 'object' || Array.isArray(value)) return null
    return value as Record<string, unknown>
}

function text(value: unknown, fallback: string): string {
    const raw = typeof value === 'string' ? value.trim() : ''
    return raw || fallback
}

function noticesFrom(value: unknown, prefix: string): AlertNotice[] {
    if (!Array.isArray(value)) return []
    return value.flatMap((item, index) => {
        const row = asRecord(item)
        if (!row) return []
        const title = text(row.title ?? row.message ?? row.name, '未命名提醒')
        const body = text(row.body ?? row.message, '')
        return [{ id: text(row.id, `${prefix}-${index}`), title, body }]
    })
}

export function alertPageSections(payload: unknown): AlertSections {
    const root = asRecord(payload)
    const data = asRecord(root?.data) ?? root
    const project = asRecord(data?.project)
    const projectAlerts = noticesFrom(project?.alerts, 'project')
    return {
        notices: noticesFrom(data?.notices, 'policy'),
        projectAlerts,
        projectNote: projectAlerts.length ? '' : PROJECT_ALERT_EMPTY,
        priceNote: PRICE_ALERT_NOTE,
    }
}
