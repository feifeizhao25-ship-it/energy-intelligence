const PATHS = [
    {
        title: '业主路径',
        steps: ['先填写角色和省份', '建立一个项目', '对比朝向时只使用已保存的测算', '电价以合同填写为准，文件更新后标出待重算'],
    },
    {
        title: '运维路径',
        steps: ['接入实测数据后再看性能比', '缺测标出，不插值', '清洗和组串异常只展示已接入的记录'],
    },
    {
        title: '户用路径',
        steps: ['用区间说明，不给单点承诺', '合同核对清单逐条对照原文', '不因为免费档推送升级'],
    },
];

/** 演示路径只列步骤，不填装机、电价或真人验收结论。 */
export default function JourneysPage() {
    return (
        <main className="mx-auto max-w-3xl px-6 py-10">
            <h1 className="text-2xl font-black">演示路径</h1>
            <p className="mt-3 text-sm leading-6 text-slate-600">这些是功能走查步骤，不是真实用户记录。数字待审核，这里不预填装机容量或电价。</p>
            <div className="mt-6 space-y-4">
                {PATHS.map((path) => (
                    <section key={path.title} className="rounded-2xl border border-slate-200 bg-white p-5">
                        <h2 className="font-bold">{path.title}</h2>
                        <ol className="mt-2 list-decimal space-y-1 pl-5 text-sm text-slate-700">
                            {path.steps.map((step) => <li key={step}>{step}</li>)}
                        </ol>
                    </section>
                ))}
            </div>
        </main>
    );
}
