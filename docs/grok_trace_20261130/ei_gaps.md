# 新能源智库 / EnergyIQ 差距清单

记录日期：2026-11-30。这是对照表快照，不是本文件提交时的实现结论。「需主人定」的价格、法律文本、审核人、备案号、上线平台没有在这里写成正式值。

| 行ID | 产品 | 需求 | 缺口说明 | 代码证据 | 已有PR |
|---|---|---|---|---|---|
| XG-能25 | 新能源智库 | 导出 PDF 作者为用户或产品名、常规字重 | — | 11-24 推断作者 (anonymous) | energy#231 |
| XG-能24 | 新能源智库 | 工作台按角色出不同模块与默认工具 | — | personalized:true 但偏好为空 | energy#240 |
| XG-能23 | 新能源智库 | 视觉统一、企业页不溢出、用词「储能系统」 | — | 11-24 实测 | energy#229,#239 |
| XG-能21 | 新能源智库 | 助手页不被顶栏压住；反馈「有帮助/没帮助」；无出处数字删除 | — | 11-24 实测 | energy#228,#238 |
| XG-能19 | 新能源智库 | 内部说明不出现在界面 | — | 商户号密钥、示例数据、版本号、示例成员 | energy#220,#237 |
| XG-能18 | 新能源智库 | 错误中文；字段名不外露；cleaning_cost 人民币；日期本地 | 错误翻译层 | Not authenticated、Input should be… | energy#222,#223,#236 |
| XG-能17 | 新能源智库 | 风电/光伏不预填北京，标未核验 | 需回归 | calculator/wind 预填 | energy#225 |
| XG-能16 | 新能源智库 | 无模型时返回条款原文节选 | — | 答非所问 | energy#235 |
| XG-能14 | 新能源智库 | 不能回收时返回空并显示寿命期内无法回收，不用 99.0 | 占位值 | finance_service.py 默认 99；finance.py payback=99.0 | energy#172 |
| XG-能13 | 新能源智库 | dni 为法向直射或改名；忽略参数时说明；等级只留国标 | — | dni+dhi=ghi | energy#245 |
| XG-能11 | 新能源智库 | 拒答计次到 429；拒答不可导出 | — | 额度未被真实触发；拒答可导出 | energy#232 |
| XG-能10 | 新能源智库 | 政策页未登录展示公开摘要或登录后查看 | — | 政策库未连接 | energy#227 |
| XG-能9 | 新能源智库 | 网页登录可用；未登录显示请先登录 | 测试登录仅开发构建 | 短信登录未形成会话 | energy#219,#224 |
| XG-能8 | 新能源智库 | 导出成功后计数；免费 PDF 水印；第 4 次被拒 | 计数未写入 | billing.py report_exports 展示但导出后仍 0/3 | energy#217 |
| XG-能7 | 新能源智库 | 市场趋势接真实数据并带发布日期，或国内下线；中文人民币 | 常量冒充实时 | research.py 写死 IEA WEO 2024, IRENA, BNEF | energy#214 |
| XG-能5 | 新能源智库 | 报告复用测算接口同一套函数；单位统一；用户输入标用户提供 | 两套数 | reports.py 自带 _calc_irr | energy#212 |
| XG-能4 | 新能源智库 | 分开全投资税前/税后与资本金 IRR；含折旧；回收期标口径 | 口径混同、无折旧 | finance_service.py equity_irr=irr | energy#212 |
| XG-能3 | 新能源智库 | 储能净收入=放电量×峰价−充电量×谷价；LCOS 两口径 | 公式错 | finance.py cashflows += discharged * price_spread | energy#212 |
| XG-能2 | 新能源智库 | 库内正文完整按条切分；中文分词+同义词；拒答前放宽检索 | 入库与检索 | 正文在第六条处断 | energy#213 |
| REQ-E02 | 新能源智库 | 风电 Weibull×功率曲线 | 沿用账本：引用文件自上次复核基线到当前 main 未变动 | wind.ts Weibull×功率曲线 | — |
| REQ-E06 | 新能源智库 | 项目管理 CRUD/多项目对比 | 多项目对比未复测 | 未改 | — |
| REQ-E07 | 新能源智库 | 资源地图/NASA POWER | 沿用账本 | nasa_power_service.py | — |
| REQ-E08 | 新能源智库 | AI 助手 RAG 先检索后生成+[S1] | 引用链路未复测 | #111 未发表来源标注 | — |
| REQ-E10 | 新能源智库 | 政策库+电价时效 | 沿用账本 | policies.py；6省电价仍需人工 | — |
| REQ-E11 | 新能源智库 | 论文/文献库检索与引用 | 深度未证 | #127 文献元数据 | — |
| REQ-E15 | 新能源智库 | 配额真执行 | 仅在 fixes 分支 | PLAN_QUOTAS | — |
| REQ-E16 | 新能源智库 | 续费/降级/退款规则 | 沿用账本 | billing.py alipay/wechat | — |
| REQ-E18 | 新能源智库 | Skills 外部金标准打分 | 未引用具体代码路径 | PVWatts/PVGIS 全量对账未见 | — |
| REQ-E19 | 新能源智库 | RAG 自动补充 | 沿用账本 | rag_refresh.py 抓取快照 | — |
| REQ-E20 | 新能源智库 | 多源核验/证据链 | re-traced at head | 未改 | — |
| REQ-E21 | 新能源智库 | 数据截至声明+分省排放因子 | 未变化 | 未检出分省排放因子 | — |
| REQ-E22 | 新能源智库 | Markdown/KaTeX | 沿用账本 | AiMarkdown.tsx | — |
| REQ-E23 | 新能源智库 | 个性化仪表板非演示人设 | 沿用账本 | personal-summary.ts 已去掉演示人设；personalization_v2.py 仍有陈欣 | — |
| REQ-E24 | 新能源智库 | 国内版全中文 | 沿用账本 | 中文白名单检查需重新定位 | — |
| REQ-E28 | 新能源智库 | 运维诊断 PR/清洗/IV | re-traced at head | 未改 | — |
| REQ-E29 | 新能源智库 | 资产评级 API | 路由存在但诚实返回不可用 | asset_rating.py score=None | — |
| REQ-E30 | 新能源智库 | 开发者平台/API 访问 | 未重新追溯 | developer/docs 存在；密钥签发未核 | — |
| REQ-E32 | 新能源智库 | 成就/推荐/社区增长 | re-traced at head | 未改 | — |
| REQ-E33 | 新能源智库 | 离线/PWA/无障碍 | 离线/PWA 未验；axe 非 WCAG 认证 | axe smoke | — |
| REQ-E34 | 新能源智库 | 品牌统一艾瑞能见 | 沿用账本 | manifest.json | — |
| REQ-E36 | 新能源智库 | 每晚截图+语言扫描 CI | 未重新追溯 | 有定时流水线；专门截图+语言门禁未见 | — |
| REQ-D3-01 | 新能源智库 | 输出与测试准确性 | 未重新追溯 | 确定性计算与固定测试集分散 | — |
| REQ-D3-02 | 新能源智库 | 文化差异与行为习惯 | 未重新追溯 | 按用户主动选择适配未统一 | — |
| REQ-D3-04 | 新能源智库 | 中英隔离 | 未重新追溯 | overseas_gate/refuse_if_cn | — |
| REQ-D3-05 | 新能源智库 | 国际 UI 独立信息架构 | 未重新追溯 | web-int 独立页，未接全后端 | — |
| REQ-D3-06 | 新能源智库 | 会员权益单一注册表 | 基线后有变动，未逐行复核 | entitlements.json | — |
| REQ-D3-08 | 新能源智库 | 五种时间 | 未重新追溯 | 五种时间未齐全 | — |
| REQ-D3-09 | 新能源智库 | 公式图片视频正确显示 | 未重新追溯 | KaTeX；字幕/封面/授权未见 | — |
| REQ-D3-11 | 新能源智库 | Skills/RAG 场景矩阵 | 未变化 | eval_scenarios.py | — |
| REQ-D3-12 | 新能源智库 | 国内合规 | 未重新追溯 | 需法律核对，非本轮代定 | — |
| REQ-D3-13 | 新能源智库 | 个性化 why/不再推荐/记忆可删 | 沿用账本 | personal-summary.ts | — |
| REQ-D3-14 | 新能源智库 | WCAG 2.2 AA | axe 不是认证 | axe smoke | — |
| REQ-D3-16 | 新能源智库 | 真实 UI 验收 5人×7天 | 非代码证据 | 无原生真机验收 | — |
| REQ-D3-17 | 新能源智库 | PDF 与 Word 排版 | 未重新追溯 | 报告模板未逐页验证 | — |
| REQ-D3-19 | 新能源智库 | 5类用户连续7天 | 非代码证据 | 无 20 用户×7 天证据 | — |
| REQ-D3-19-E | 新能源智库 | 5类用户主卡 | 沿用账本 | personalization_v2.py 含陈欣种子 | — |
| REQ-D3-P | 新能源智库 | P0-P3 总纲 | 未重新追溯 | 真实支付退款/负载/回滚属上线项 | — |
| REQ-D6-02 | 新能源智库 | 国内付款走后端 | 沿用账本 | alipay notify 存在 | — |
| REQ-R5X-3 | 新能源智库 | 顺时注册表删 enterprise | 其他产品 | shunshi 仓库，不在本仓改 | — |
| REQ-R5X-5 | 新能源智库 | 席位 1/1/3/10/10 | 展示与注册表不一致 | 需主人定口径，不在本轮改档位 | — |
| REQ-R5X-6 | 新能源智库 | 见己额度 | 其他产品 | jianji 仓库 | — |
| B2-P1007-5 | 新能源智库 | 不得删除 AI 生成标识 | 流程项 | 不读 .env | — |
| B2-R1007-4 | 新能源智库 | PR/LCOE/碳因子门禁 | 未重新追溯 | 碳因子与折现 LCOE 需复算 | — |
| B2-R1007-5 | 新能源智库 | 两套光伏引擎；写死电价 | 未重新追溯 | 脱硫煤标杆价未核 | — |
| B2-R1007-6 | 新能源智库 | 首页夸张表述；工作台个性化；政策审核后台 | 部分已收文案 | 政策审核人待主人定 | — |
| B2-E05-02 | 新能源智库 | 角色加政府/园区；免费版按省份首页 | 未重新追溯 | 未见政府/园区角色验证 | — |
| B2-E05-03 | 新能源智库 | 结果页白话指标与口径库 | 沿用账本 | glossary 存在；逐页未验 | — |
| B2-E05-04 | 新能源智库 | 国内树删除英文首页 | 沿用账本 | domestic-only.test.ts | — |
| B2-E05-07 | 新能源智库 | 电价每周检查与页脚截至 | 沿用账本 | 页脚截至已有；30 天不漏跑未验 | — |
| B2-E05-08 | 新能源智库 | KaTeX、PDF 图、国内底图、设计令牌 | 审图号待主人定 | 国内地图走瓦片代理 | — |
| B2-E05-09 | 新能源智库 | 场景表与孤儿工具为 0 | 孤儿工具=0 未验 | tool-catalog.test.ts | — |
| B2-E05-11 | 新能源智库 | CI 截图五画像 | 非本轮可静态完成 | 无截图基线 | — |
| B2-E05-12 | 新能源智库 | 报告结构与 IRR<6% 不建议立项 | 未重新追溯 | 不兜底苏州/300万 | — |
| B2-E05-13 | 新能源智库 | 五人设计旅程 | 非代码验收 | 碳因子 0.5306 有测试 | — |
| B2-D5-1-3 | 新能源智库 | 单一计算内核；分省排放因子 | 分省排放因子仍无 | intl-kernel-consistency.test.ts | — |
| B2-D5-1-5 | 新能源智库 | Weibull×功率曲线；windpowerlib<3% | 对照未见 | wind.ts | — |
| B2-D5-1-6 | 新能源智库 | 外部金标准每周对账 | 沿用账本 | energy_weekly_sources.json | — |
| B2-D5-3-1 | 新能源智库 | 先说人话再给术语 | 原句未见 | glossary 存在 | — |
| B2-D5-4-1 | 新能源智库 | 国内无英文残留 | 沿用账本 | domestic-only.test.ts | — |
| B2-D5-7-4 | 新能源智库 | rag_refresh 自动补充 | 审核链未核 | rag_refresh.py | — |
| B2-D5-7-5 | 新能源智库 | 多源验证+来源徽章 | 徽章 UI 未核 | verification.ts | — |
| B2-D5-9-1 | 新能源智库 | Markdown+KaTeX | re-traced | 未改 | — |
| B2-D5-11-1 | 新能源智库 | 场景×技能×语料矩阵 | re-traced | 未改 | — |
| B2-D5-13-1 | 新能源智库 | 个性化接真实画像 | 仍含陈欣种子 | personalization_v2.py | — |
| B2-D5-16-1 | 新能源智库 | 每晚截图+语言扫描 | 门禁未见 | workflows cron | — |
| B2-D5-17-1 | 新能源智库 | 报告结构；Excel/PPT | #118 跳过 | office export | — |
| B2-D5-18-1 | 新能源智库 | 技能挂文献+外部打分 | 外部打分未见 | global_view.py | — |
| B2-D5-19-1 | 新能源智库 | 5×7 设计可测试 | 同 REQ-D3-19-E | — | — |
| B2-D5-O-2 | 新能源智库 | 底线守卫三处执行 | 未逐点复测 | bottom-line | — |
| B2-D5-O-5 | 新能源智库 | 可观测性与成本护栏 | 护栏全集未核完 | rate-limit | — |
| B2-D5-19P | 新能源智库 | 三人旅程端到端 | 未端到端验证 | IEC61724/OM-001 技能存在 | — |
| B2-D5-16D | 新能源智库 | staging 五账号与截图门禁 | 未见 | — | — |
| B2-D5-18T | 新能源智库 | 两套 AI 工具合并；v³ 均值不得进生产 | 两套执行器未合并 | — | — |
| B2-E15-D04 | 新能源智库 | 令牌类型校验；报告目录可写；现金流公式 | financial_utils 未核 | — | — |
| B2-E15-D05 | 新能源智库 | PR 70-90%；PDF 不缺字 | 沿用账本 | calculation-report.test.ts | — |
| B2-E15-D06-11 | 新能源智库 | 国内 compose、注销、无演示数据 | 未逐项核 | render_cn_compose | — |
| B10-017 | 新能源智库 | 注销删除顺序 | 未复跑注销套件 | — | — |
| B10-019 | 新能源智库 | 未登录不伪造 AI 收益 | web-frontend 去留待主人定 | — | — |
| B10-021 | 新能源智库 | 上线前八项 | 不当单次授权 | 历史建议 | — |
| B12-004 | 新能源智库 | 历史补丁说明 | 非当前唯一证据 | — | — |
| B12-006 | 新能源智库 | Magic Link 与会话覆盖 | 会话覆盖未复测 | #133 | — |
| B13-002 | 新能源智库 | 完成定义方法论 | 不当未修唯一证据 | — | — |
| B13-005 | 新能源智库 | DIGEST 索引 | 以已批准原文为准 | — | — |
| B16-006 | 新能源智库 | README 与 android-global | 部分实现 | README 已是产品名；android-global README 仍像脚手架 | — |
| B16-007 | 新能源智库 | 后端 README 宣称的 API | 需确认是否真接 | — | — |
| B16-009 | 新能源智库 | 护城河完成度自评 | 文档概念，非实现授权 | — | — |
| B16-010 | 新能源智库 | 历史质量快照 | 非现行缺口 | — | — |
| B17-001 | 新能源智库 | 二月完成度快照 | 不当现行验收 | — | — |
| B17-002 | 新能源智库 | 开放 API 文档 | 可用性未核 | — | — |
| B17-003 | 新能源智库 | 运维完成总结 | 非现行验收 | — | — |
| B18-003 | 新能源智库 | ios README 仍为脚手架 | 应用代码非空模板 | ios-cn/ios-global README | — |
| B18-004 | 新能源智库 | 中英隔离与报告分市场 | 落地程度需再对照 | — | — |
| B18-005 | 新能源智库 | 部署指南 Stripe | 线上闭环未验 | — | — |
| B18-006 | 新能源智库 | 证据链与导出 QA | 演示数据记录 | — | — |
| B18-007 | 新能源智库 | 报告样例标明演示数据 | 国际样例地点占位 | — | — |
| U-智-ENT1 | EnergyIQ | 国际权益单一来源 | — | 见智1/智2 | energy#221 |
| XG-智14 | EnergyIQ | 按角色个性化 | — | 偏好全空 | energy#240 |
| XG-智12 | EnergyIQ | 文献过滤、摘要、LaTeX、市场日期 | — | 曾返回天体物理论文 | energy#244 |
| XG-智11 | EnergyIQ | 404/401 文案、手机账单、水合 | 需回归 | #243 | energy#243 |
| XG-智10 | EnergyIQ | 去中文与国内残留 | — | OpenAPI/CNY/A4/GB/T 7714 | energy#233,#242 |
| XG-智8 | EnergyIQ | 风功率密度 Weibull | 公式 | resource_service 曾用月均风速立方 | energy#216 |
| XG-智5 | EnergyIQ | 披露折现率/税率/MACRS；分开 IRR | — | 同能4 | energy#212 |
| XG-智4 | EnergyIQ | 报告复用测算；LCOE 为成本现值除发电量现值 | — | 同能5 | energy#212 |
| XG-智2 | EnergyIQ | 账单页不写未上线 SSO/SLA | — | 注册表 sso:false | energy#221 |
| REQ-E25 | EnergyIQ | 国际版独立市场包/全英文 | 市场包已建；接后端仍静态 | web-int market-pack.json | — |
| REQ-R5-3 | EnergyIQ | 币种 USD；只显示 Stripe 实际价格 | Stripe Price 需用户配置 | pricing 页 | — |
| B2-D5-2-1 | EnergyIQ | 国际版市场包配置 | 全仓无统一 market-pack | — | — |
| B2-D5-5-1 | EnergyIQ | 国际版非静态站；Privacy/Terms/Cookie | Cookie 法律正文待主人定 | web-int | — |
| REQ-E02 | EnergyIQ | 风电 Weibull×功率曲线 | 沿用账本：引用文件自上次复核基线到当前 main 未变动 | wind.ts Weibull×功率曲线 | — |
| REQ-E06 | EnergyIQ | 项目管理 CRUD/多项目对比 | 多项目对比未复测 | 未改 | — |
| REQ-E07 | EnergyIQ | 资源地图/NASA POWER | 沿用账本 | nasa_power_service.py | — |
| REQ-E08 | EnergyIQ | AI 助手 RAG 先检索后生成+[S1] | 引用链路未复测 | #111 未发表来源标注 | — |
| REQ-E10 | EnergyIQ | 政策库+电价时效 | 沿用账本 | policies.py；6省电价仍需人工 | — |
| REQ-E11 | EnergyIQ | 论文/文献库检索与引用 | 深度未证 | #127 文献元数据 | — |
| REQ-E15 | EnergyIQ | 配额真执行 | 仅在 fixes 分支 | PLAN_QUOTAS | — |
| REQ-E16 | EnergyIQ | 续费/降级/退款规则 | 沿用账本 | billing.py alipay/wechat | — |
| REQ-E18 | EnergyIQ | Skills 外部金标准打分 | 未引用具体代码路径 | PVWatts/PVGIS 全量对账未见 | — |
| REQ-E19 | EnergyIQ | RAG 自动补充 | 沿用账本 | rag_refresh.py 抓取快照 | — |
| REQ-E20 | EnergyIQ | 多源核验/证据链 | re-traced at head | 未改 | — |
| REQ-E21 | EnergyIQ | 数据截至声明+分省排放因子 | 未变化 | 未检出分省排放因子 | — |
| REQ-E22 | EnergyIQ | Markdown/KaTeX | 沿用账本 | AiMarkdown.tsx | — |
| REQ-E23 | EnergyIQ | 个性化仪表板非演示人设 | 沿用账本 | personal-summary.ts 已去掉演示人设；personalization_v2.py 仍有陈欣 | — |
| REQ-E24 | EnergyIQ | 国内版全中文 | 沿用账本 | 中文白名单检查需重新定位 | — |
| REQ-E28 | EnergyIQ | 运维诊断 PR/清洗/IV | re-traced at head | 未改 | — |
| REQ-E29 | EnergyIQ | 资产评级 API | 路由存在但诚实返回不可用 | asset_rating.py score=None | — |
| REQ-E30 | EnergyIQ | 开发者平台/API 访问 | 未重新追溯 | developer/docs 存在；密钥签发未核 | — |
| REQ-E32 | EnergyIQ | 成就/推荐/社区增长 | re-traced at head | 未改 | — |
| REQ-E33 | EnergyIQ | 离线/PWA/无障碍 | 离线/PWA 未验；axe 非 WCAG 认证 | axe smoke | — |
| REQ-E34 | EnergyIQ | 品牌统一艾瑞能见 | 沿用账本 | manifest.json | — |
| REQ-E36 | EnergyIQ | 每晚截图+语言扫描 CI | 未重新追溯 | 有定时流水线；专门截图+语言门禁未见 | — |
| REQ-D3-01 | EnergyIQ | 输出与测试准确性 | 未重新追溯 | 确定性计算与固定测试集分散 | — |
| REQ-D3-02 | EnergyIQ | 文化差异与行为习惯 | 未重新追溯 | 按用户主动选择适配未统一 | — |
| REQ-D3-04 | EnergyIQ | 中英隔离 | 未重新追溯 | overseas_gate/refuse_if_cn | — |
| REQ-D3-05 | EnergyIQ | 国际 UI 独立信息架构 | 未重新追溯 | web-int 独立页，未接全后端 | — |
| REQ-D3-06 | EnergyIQ | 会员权益单一注册表 | 基线后有变动，未逐行复核 | entitlements.json | — |
| REQ-D3-08 | EnergyIQ | 五种时间 | 未重新追溯 | 五种时间未齐全 | — |
| REQ-D3-09 | EnergyIQ | 公式图片视频正确显示 | 未重新追溯 | KaTeX；字幕/封面/授权未见 | — |
| REQ-D3-11 | EnergyIQ | Skills/RAG 场景矩阵 | 未变化 | eval_scenarios.py | — |
| REQ-D3-12 | EnergyIQ | 国内合规 | 未重新追溯 | 需法律核对，非本轮代定 | — |
| REQ-D3-13 | EnergyIQ | 个性化 why/不再推荐/记忆可删 | 沿用账本 | personal-summary.ts | — |
| REQ-D3-14 | EnergyIQ | WCAG 2.2 AA | axe 不是认证 | axe smoke | — |
| REQ-D3-16 | EnergyIQ | 真实 UI 验收 5人×7天 | 非代码证据 | 无原生真机验收 | — |
| REQ-D3-17 | EnergyIQ | PDF 与 Word 排版 | 未重新追溯 | 报告模板未逐页验证 | — |
| REQ-D3-19 | EnergyIQ | 5类用户连续7天 | 非代码证据 | 无 20 用户×7 天证据 | — |
| REQ-D3-19-E | EnergyIQ | 5类用户主卡 | 沿用账本 | personalization_v2.py 含陈欣种子 | — |
| REQ-D3-P | EnergyIQ | P0-P3 总纲 | 未重新追溯 | 真实支付退款/负载/回滚属上线项 | — |
| REQ-D6-02 | EnergyIQ | 国内付款走后端 | 沿用账本 | alipay notify 存在 | — |
| B2-D5-1-3 | EnergyIQ | 单一计算内核；分省排放因子 | 分省排放因子仍无 | intl-kernel-consistency.test.ts | — |
| B2-D5-1-5 | EnergyIQ | Weibull×功率曲线；windpowerlib<3% | 对照未见 | wind.ts | — |
| B2-D5-1-6 | EnergyIQ | 外部金标准每周对账 | 沿用账本 | energy_weekly_sources.json | — |
| B2-D5-3-1 | EnergyIQ | 先说人话再给术语 | 原句未见 | glossary 存在 | — |
| B2-D5-4-1 | EnergyIQ | 国内无英文残留 | 沿用账本 | domestic-only.test.ts | — |
| B2-D5-7-4 | EnergyIQ | rag_refresh 自动补充 | 审核链未核 | rag_refresh.py | — |
| B2-D5-7-5 | EnergyIQ | 多源验证+来源徽章 | 徽章 UI 未核 | verification.ts | — |
| B2-D5-9-1 | EnergyIQ | Markdown+KaTeX | re-traced | 未改 | — |
| B2-D5-11-1 | EnergyIQ | 场景×技能×语料矩阵 | re-traced | 未改 | — |
| B2-D5-13-1 | EnergyIQ | 个性化接真实画像 | 仍含陈欣种子 | personalization_v2.py | — |
| B2-D5-16-1 | EnergyIQ | 每晚截图+语言扫描 | 门禁未见 | workflows cron | — |
| B2-D5-17-1 | EnergyIQ | 报告结构；Excel/PPT | #118 跳过 | office export | — |
| B2-D5-18-1 | EnergyIQ | 技能挂文献+外部打分 | 外部打分未见 | global_view.py | — |
| B2-D5-19-1 | EnergyIQ | 5×7 设计可测试 | 同 REQ-D3-19-E | — | — |
| B2-D5-O-2 | EnergyIQ | 底线守卫三处执行 | 未逐点复测 | bottom-line | — |
| B2-D5-O-5 | EnergyIQ | 可观测性与成本护栏 | 护栏全集未核完 | rate-limit | — |
| B2-D5-19P | EnergyIQ | 三人旅程端到端 | 未端到端验证 | IEC61724/OM-001 技能存在 | — |
| B2-D5-16D | EnergyIQ | staging 五账号与截图门禁 | 未见 | — | — |
| B2-D5-18T | EnergyIQ | 两套 AI 工具合并；v³ 均值不得进生产 | 两套执行器未合并 | — | — |
| B12-006 | EnergyIQ | Magic Link 与会话覆盖 | 会话覆盖未复测 | #133 | — |
| B13-005 | EnergyIQ | DIGEST 索引 | 以已批准原文为准 | — | — |
| B16-006 | EnergyIQ | README 与 android-global | 部分实现 | README 已是产品名；android-global README 仍像脚手架 | — |
| B16-007 | EnergyIQ | 后端 README 宣称的 API | 需确认是否真接 | — | — |
| B16-009 | EnergyIQ | 护城河完成度自评 | 文档概念，非实现授权 | — | — |
| B16-010 | EnergyIQ | 历史质量快照 | 非现行缺口 | — | — |
| B17-001 | EnergyIQ | 二月完成度快照 | 不当现行验收 | — | — |
| B17-002 | EnergyIQ | 开放 API 文档 | 可用性未核 | — | — |
| B17-003 | EnergyIQ | 运维完成总结 | 非现行验收 | — | — |
| B18-003 | EnergyIQ | ios README 仍为脚手架 | 应用代码非空模板 | ios-cn/ios-global README | — |
| B18-004 | EnergyIQ | 中英隔离与报告分市场 | 落地程度需再对照 | — | — |
| B18-005 | EnergyIQ | 部署指南 Stripe | 线上闭环未验 | — | — |
| B18-006 | EnergyIQ | 证据链与导出 QA | 演示数据记录 | — | — |
| B18-007 | EnergyIQ | 报告样例标明演示数据 | 国际样例地点占位 | — | — |

共 200 行。
