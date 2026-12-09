'use client'

import { useState, type FormEvent } from 'react'

import { cnReportGenerateBody, cnReportGenerateMessage } from '@/lib/reports/generate-body'

const TYPES = [
    ['feasibility', '可行性研究'],
    ['investment', '测算'],
    ['compliance', '合规'],
    ['esg', 'ESG'],
] as const

export default function GenerateReportPage() {
    const [projectId, setProjectId] = useState('')
    const [reportType, setReportType] = useState('feasibility')
    const [format, setFormat] = useState('pdf')
    const [message, setMessage] = useState('填写已保存的项目编号后再生成。不会补电价。')

    async function submit(event: FormEvent) {
        event.preventDefault()
        const input = { projectId, reportType, format }
        const blocked = cnReportGenerateMessage(input)
        const body = cnReportGenerateBody(input)
        if (!body || blocked) {
            setMessage(blocked ?? '没有生成报告。')
            return
        }
        const response = await fetch('/api/v1/reports/generate', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(body),
        })
        if (!response.ok) {
            setMessage('报告没有生成。')
            return
        }
        setMessage('已提交。报告还在生成，这里不展示测算数字。')
    }

    return (
        <main className="mx-auto max-w-3xl p-6">
            <h1 className="text-xl font-semibold">生成报告</h1>
            <form onSubmit={submit} className="mt-4 space-y-3">
                <label className="block text-sm">
                    已保存的项目编号
                    <input className="mt-1 w-full rounded-xl border px-3 py-2" value={projectId} onChange={(event) => setProjectId(event.target.value)} />
                </label>
                <label className="block text-sm">
                    类型
                    <select className="mt-1 w-full rounded-xl border px-3 py-2" value={reportType} onChange={(event) => setReportType(event.target.value)}>
                        {TYPES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
                    </select>
                </label>
                <label className="block text-sm">
                    格式
                    <select className="mt-1 w-full rounded-xl border px-3 py-2" value={format} onChange={(event) => setFormat(event.target.value)}>
                        <option value="pdf">PDF</option>
                        <option value="docx">Word</option>
                    </select>
                </label>
                <button className="rounded-xl bg-slate-900 px-4 py-2 text-sm text-white" type="submit">提交</button>
            </form>
            <p className="mt-3 text-sm" data-testid="report-request-message">{message}</p>
        </main>
    )
}
