const REPORT_TYPES = new Set(['feasibility', 'investment', 'compliance', 'esg'])
const REPORT_FORMATS = new Set(['pdf', 'docx'])

export const REPORT_NEEDS_PROJECT = '请填写已保存的项目编号。没有生成报告。'
export const REPORT_BAD_CHOICE = '报告类型或格式不在接口接受的范围内。没有生成报告。'

export type ReportGenerateBody = {
    project_id: string
    report_type: string
    format: string
}

export function cnReportGenerateBody(input: {
    projectId?: string
    reportType?: string
    format?: string
}): ReportGenerateBody | null {
    const projectId = (input.projectId ?? '').trim()
    const reportType = (input.reportType ?? '').trim()
    const format = (input.format ?? '').trim()
    if (!projectId) return null
    if (!REPORT_TYPES.has(reportType) || !REPORT_FORMATS.has(format)) return null
    return { project_id: projectId, report_type: reportType, format }
}

export function cnReportGenerateMessage(input: {
    projectId?: string
    reportType?: string
    format?: string
}): string | null {
    if (!(input.projectId ?? '').trim()) return REPORT_NEEDS_PROJECT
    if (cnReportGenerateBody(input)) return null
    return REPORT_BAD_CHOICE
}
