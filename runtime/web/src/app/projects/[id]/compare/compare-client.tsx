'use client';

import { useEffect, useState } from 'react';

type Project = {
    id?: string;
    name?: string;
    projectType?: string;
    type?: string;
    status?: string;
    province?: string;
    capacityMw?: number;
    capacity_mw?: number;
};

function text(value: unknown): string {
    if (value === null || value === undefined || value === '') return '未填写';
    return String(value);
}

/** 只对照项目里已经保存的字段，不补收益率或投资额。 */
export function CompareProjects() {
    const [projects, setProjects] = useState<Project[]>([]);
    const [left, setLeft] = useState(0);
    const [right, setRight] = useState(1);
    const [failed, setFailed] = useState(false);

    useEffect(() => {
        fetch('/api/projects')
            .then((response) => response.json())
            .then((data) => setProjects(Array.isArray(data?.data) ? data.data : []))
            .catch(() => setFailed(true));
    }, []);

    if (failed) return <p className="text-sm">项目列表暂时不可用。</p>;
    if (projects.length < 2) {
        return <p className="text-sm leading-6 text-[var(--ink-soft)]">还没有可对照的测算记录。这里不展示示例内部收益率、度电成本或初始投资。</p>;
    }
    const a = projects[left] ?? projects[0];
    const b = projects[right] ?? projects[1];
    const rows = [
        ['名称', text(a.name), text(b.name)],
        ['类型', text(a.projectType ?? a.type), text(b.projectType ?? b.type)],
        ['状态', text(a.status), text(b.status)],
        ['省份', text(a.province), text(b.province)],
        ['容量 MW', text(a.capacityMw ?? a.capacity_mw), text(b.capacityMw ?? b.capacity_mw)],
    ];
    return (
        <div className="space-y-3">
            <div className="flex gap-3">
                <label className="text-sm">左侧
                    <select aria-label="左侧项目" className="ml-2 rounded border px-2 py-1" value={left} onChange={(event) => setLeft(Number(event.target.value))}>
                        {projects.map((project, index) => <option key={project.id ?? index} value={index}>{project.name || `项目 ${index + 1}`}</option>)}
                    </select>
                </label>
                <label className="text-sm">右侧
                    <select aria-label="右侧项目" className="ml-2 rounded border px-2 py-1" value={right} onChange={(event) => setRight(Number(event.target.value))}>
                        {projects.map((project, index) => <option key={project.id ?? index} value={index}>{project.name || `项目 ${index + 1}`}</option>)}
                    </select>
                </label>
            </div>
            <table className="w-full text-sm">
                <tbody>
                    {rows.map(([label, one, two]) => (
                        <tr key={label} className="border-t">
                            <th className="py-2 text-left font-medium">{label}</th>
                            <td>{one}</td>
                            <td>{two}</td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
}
