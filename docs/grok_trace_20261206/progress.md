# 进度表 2026-12-06
对照实施清单（main `4975389a`）。只开 PR，不合并。

## 本轮 PR
| PR | 标题 | 提交 | CI（抽样，未等完全部跑完） |
|---|---|---|---|
| [#271](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/271) | iOS 国内版资源页接入国内底图 | `6ccb41b5` | 后端测试成功；Node 依赖审计失败/取消；其余多项仍在排队。该 PR 未改 Node 依赖。 |
| [#272](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/272) | EnergyIQ 国际权益登记表 | `41efcca6` | 同上，web-global 依赖审计失败，其余多项排队。 |
| [#273](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/273) | XG-能2 RAG 按条切分与同义词 | `8d9cd608` | runtime/web 依赖审计失败，多项排队。 |
| [#274](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/274) | XG-能4 / XG-能14 三套收益率与空回收期 | `477f4cf8` | 打开时检查大多仍在排队，抽样页未见失败结论。 |

未改 EI #260、#261、#262、#265。

## 第二轮（2026-12-06 续）

依赖审计在 main 上同样失败，不是这几个 PR 改出来的。单独开了 #276。并把同一提交拣到 #271–#275，否则那些分支的 CI 仍会因旧锁文件失败。

| PR | 标题 | 提交 | 说明 |
|---|---|---|---|
| [#276](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/276) | 修复 main 上已有的高危依赖审计 | `5a68ff75` | cross-spawn 7.1.1、ws ^8.23.0、dompurify ^3.5.0。`pnpm audit --audit-level high` 退出码 0。 |
| [#277](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/277) | 没有快照时报告走财务引擎 | `c2c499d9` | XG-智4。叠在 #276 上。 |
| [#279](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/279) | 网页资料兜底按文号精确匹配 | `ffc0d229` | XG-能1 的网页兜底。叠在 #276 上。 |
| [#280](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/280) | 去掉 SSO 未上线这句 | `c7daa3d3` | XG-智2。web-int 删文案，web-global 用测试锁住。叠在 #276 上。 |
| [#281](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/281) | 未核实省电价不再预填 | `3be55b7f` | XG-能20。31 省在表里，价格为空，标「待核实」。叠在 #276 上。 |
| [#282](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/282) | 国际模型与语音开关默认关闭 | `2222a204` | U-智-MODEL。不绑定供应商。叠在 #276 上。 |
| [#283](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/283) | 资料库单源、时效说明与温度面积单位 | `91f1c048` | XG-智6 手机、XG-能15、XG-智13 手机、XG-智11 图表与账单排版。基于 #276。 |
| [#284](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/284) | 国内资源说明、资料时间与可见品牌名 | `fce8dc0f` | 新能源智库用户功能里能在代码里补的 7 条。基于 #276。 |
| [#285](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/285) | 企业版与趋势默认关闭，论文无权威来源时待审核 | `e8a4bb6f` | 用户功能剩余可改部分。`SHOW_ENTERPRISE`、`SHOW_TRENDS` 默认关闭。基于 #276。 |
| [#286](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/286) | 回答注明数据截至，外部基准默认不打分 | `947c2abf` | 新能源智库 AI。不编日期、不给分数。 |
| [#287](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/287) | 自助退款、开发者接口和家庭席位默认关闭 | `2bc92317` | 新能源智库会员。不写人数或金额。 |
| [#288](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/288) | 资料没有审核状态时保持待审核 | `a4a017d1` | 新能源智库内容库。不新增审核人。 |
| [#289](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/289) | EnergyIQ answers state the data-as-of line | `71595e00` | EnergyIQ AI。 |
| [#290](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/290) | EnergyIQ refunds, developer API, and family seats stay closed | `90209582` | EnergyIQ 会员。 |
| [#291](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/291) | Blank EnergyIQ library entries stay pending review | `2e9f847e` | EnergyIQ 内容库。 |
| [#292](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/292) | 三端地图可以拖动、缩放和点选 | `1498ba08` | 选址点选。国内腾讯瓦片，EnergyIQ 默认 OpenStreetMap。审图号不写编号。 |
| [#293](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/293) | 资源评估按后端字段显示，缺测不再变成 0 和 A | `19b3ac31` | iOS 真机 P0-1。认 ghi、score、gb_grade、mean_speed。 |
| [#294](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/294) | 光伏财务不再把性能系数当成容量系数 | `810d56f3` | iOS 真机 P0-2。万元换算，人民币且不套 ITC。税率待拍板。 |
| [#295](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/295) | 冷启动从安全存储恢复登录 | `9ffe9a3b` | iOS 真机 P1。401 时用刷新令牌。 |
| [#296](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/296) | 渲染失败的兜底页保留返回按钮 | `d60bd4ee` | iOS 真机 P2。 |
| [#297](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/297) | 数字键盘上方增加完成 | `7eafbc80` | iOS 真机 P2。 |
| [#298](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/298) | 资源评估页在腾讯底图上选点 | `2ab376e8` | 叠在 #292 上。光伏和风资源评估页选点。没有密钥时为空状态。 |
| [#300](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/300) | 地图标出已保存坐标的项目和电站 | `a618796e` | 基于 #292。0,0 和缺坐标不画点。 |
| [#301](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/301) | 用离线辐照样本给省级地区上色 | `c2024d2d` | 基于 #292。不画未经许可的省界。 |
| [#302](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/302) | 项目详情显示已保存坐标的位置图 | `1db8730f` | 基于 #292。没有坐标时为空状态。 |
| [#303](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/303) | 资源页可以切换辐照和风速图层 | `865588db` | 基于 #292。离线样本。EnergyIQ 图层未配置。 |
| [#304](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/304) | 政策可以按已有地区筛选 | `f5a93349` | 基于 #292。不编造政策。 |
| [#305](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/305) | EnergyIQ 默认改用 DeepSeek | `eec66f26` | 2026-12-07 拍板。模型 deepseek-chat。密钥 DEEPSEEK_API_KEY。回答英文。 |
| [#306](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/306) | EnergyIQ 默认使用 OpenStreetMap | `5056f3c0` | 基于 #292。可配置瓦片。署名保留。评估页可点选。 |
| [#307](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/307) | EnergyIQ 光伏财务改走后端 | `9c66ed25` | 不再本地估算。单位按标注送入引擎。IRR 无解显示 N/A。 |
| [#308](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/308) | EnergyIQ 断网注册提示 | `89d42d96` | 检查网络和移动数据权限。 |
| [#309](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/309) | EnergyIQ 模型不可用返回明确状态 | `4bf095e4` | 503，status=model_unavailable。不把缺资料当成回答。 |
| [#310](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/310) | EnergyIQ 无湍流数据时显示 N/A | `5860d8a0` | 不再显示 0.0%。 |
| [#311](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/311) | Open-Meteo 失败改为 503 | `cad5b442` | 重试一次。仍然失败则英文说明暂时不可用。 |
| [#312](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/312) | EnergyIQ 鉴权失败改为英文 | `7afb4925` | 国内版进程仍是中文。 |
| [#313](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/313) | EnergyIQ 应用内品牌 | `29e8e2cf` | 看得见的名字改为 EnergyIQ。 |
| [#314](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/314) | EnergyIQ 登录后仪表盘不再显示返回 | `8db82010` | 登录和注册成功后清空导航栈。 |
| [#315](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/315) | 回答保留模型生成标识 | `55e00028` | B2-P1007-5。节选不标成模型生成。 |
| [#316](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/316) | 引用来源默认待审核 | `63a0e9c2` | B2-D5-7-5。来源状态仍在卡片最上面。 |
| [#317](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/317) | 先显示白话再带出术语 | `8b78991e` | B2-D5-3-1。基于 #316。 |
| [#318](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/318) | EnergyIQ 语音留在本机 | `ade33d1c` | 供应商待拍板。不接入新供应商。 |
| [#319](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/319) | 资料审核状态为空时待审核 | `a38d3e24` | 内容库。默认不展示空白审核状态。 |
| [#320](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/320) | EnergyIQ 项目对比只对照已保存字段 | `c372c480` | REQ-E06。不足两个项目不展示收益率。 |
| [#321](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/321) | iOS 说明文件改为产品说明 | `fe1df4be` | B18-003。去掉 Flutter 起步模板。 |
| [#322](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/322) | Android 说明文件改为产品说明 | `1117f2f3` | B16-006。去掉 Flutter 起步模板。 |
| [#323](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/323) | EnergyIQ 布局默认使用本人数据 | `acdbc7cf` | REQ-E23。不默认 John Smith。 |
| [#324](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/324) | EnergyIQ 仪表盘不展示编造电价 | `d61c5ba3` | 不写 LMP、PPA 和百分比变化。 |
| [#325](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/325) | 回答按文字显示标题、加粗和公式 | `5dcd26f5` | REQ-E22、B2-D5-9-1。公式不画成图形。 |
| [#326](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/326) | 可以删除个性化记忆，账号保留 | `0297d455` | REQ-D3-13。四端确认后清空角色和已看记录。网页设置页同样可删。 |
| [#327](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/327) | EnergyIQ 三处回答都拦投资建议 | `928c1388` | B2-D5-O-2。流式、JSON、检索问答。展示前再查一遍。 |
| [#328](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/328) | 未登录页面不再展示编造的收益率 | `5fa16eae` | B10-019。不删除 web-frontend。 |
| [#329](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/329) | 锁定先检索再引用 | `98234df8` | REQ-E08。提示里先有 [S1]，依据只保留被引用的那条。 |
| [#330](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/330) | EnergyIQ 电站健康没有读数时不显示分数 | `634740dd` | REQ-E28。去掉写死的 84 分和故障。国内版不改。 |
| [#331](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/331) | 没有健康分时不再显示 0 | `92628ce4` | REQ-E28 国内版。空的 health_score 不再变成 0。 |
| [#332](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/332) | 注销时清掉订阅和下载记录 | `29769451` | B10-017。开票抬头和税号改为已注销。订单仍留存。 |
| [#333](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/333) | 邀请文案不再承诺会员天数或返现 | `a5615cb4` | REQ-E32。奖励保持 0。 |
| [#334](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/334) | 新登录替换已经打开的会话 | `093ff8c0` | B12-006。邮件登录码只能用一次。 |
| [#335](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/335) | 样例报告先写明这不是已保存的项目 | `d1b81d77` | B18-007 国内版。Word 和 PDF 开头写明样例。 |
| [#336](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/336) | EnergyIQ 没有角色时不假定一个人 | `4f5a4126` | XG-智14。四种已保存角色的模块顺序不同。 |
| [#337](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/337) | 电价页写明本周检查尚未记录 | `400338f3` | B2-E05-07。没有检查记录时不编造日期。 |
| [#338](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/338) | EnergyIQ 样例报告用英文标明不是已保存项目 | `7d650922` | B18-007 国际版。Sample only。 |
| [#339](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/339) | 结果页指标名改从口径库读取 | `96c75c10` | B2-E05-03。定义来自口径库。 |
| [#340](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/340) | EnergyIQ 市场包不包含价格和法律文本 | `8d23bc11` | B2-D5-2-1。cookie 横幅关闭。 |
| [#341](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/341) | 办公导出只写入调用方提供的行 | `8e43a015` | B2-D5-17-1。空表不补数字。 |
| [#342](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/342) | EnergyIQ 断网时不展示本机上的价格或项目 | `40778286` | REQ-E33。在线时不显示这句。 |
| [#343](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/343) | 结果页显示与报告相同的测算结论 | `d3de9a3e` | B2-E05-12。低收益不写立项。没有中值时不编收益率。 |
| [#344](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/344) | EnergyIQ 缺测资源显示 N/A | `f5589f4e` | REQ-E07。空的辐照、风速和湍流不写成 0。 |
| [#345](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/345) | 测算书里的性能比不再写成 0% | `4e3c0a8e` | B2-E15-D05。超出 70%–90% 的结果原样列出。 |
| [#346](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/346) | EnergyIQ 隐私、条款和 Cookie 页标明未配置 | `babf956c` | B2-D5-5-1。不写法律正文。Cookie 法律横幅关闭。 |
| [#347](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/347) | 后端说明只列出已经挂载的接口 | `7defaac2` | B16-007。清单对照 OpenAPI。 |
| [#348](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/348) | EnergyIQ 推荐奖励默认不发放 | `5c1bc605` | REQ-E32。未配置奖励时状态为未配置，单位为 0。 |
| [#349](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/349) | 报告缺了电价和假设时不再补样例数字 | `0eeea50b` | B2-R1007-5。缺项不计算收益率。 |
| [#350](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/350) | EnergyIQ 报告缺涨幅时写 Not provided | `f9b0e025` | B18-006。不默认 2% 或 2.5%。 |
| [#351](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/351) | 国内报告署名新能源智库 | `7e6f5170` | B18-004。国内模板不写 EnergyIQ。 |
| [#352](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/352) | EnergyIQ 文献检索不用国内语料填空 | `7b83c50c` | REQ-E11。国内版仍用原语料。 |
| [#353](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/353) | EnergyIQ 报告封面写上 EnergyIQ | `bb01fff9` | B18-004。封面不写国内产品名。 |
| [#354](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/354) | 报告不再自拟风险等级 | `dabeff35` | B18-006。没有传入的风险写未评估。 |
| [#355](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/355) | EnergyIQ 没有美元价格时不写计费周期 | `b687e489` | REQ-R5-3。不显示 0/5。 |
| [#356](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/356) | 引用通过格式检查后仍写待审核 | `2935ab65` | REQ-E20。标签是「来源格式已检查，待审核」。 |
| [#357](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/357) | EnergyIQ 报告页不再提供空的幻灯片导出 | `05659541` | B2-D5-17-1。没有行就不生成幻灯片。 |
| [#358](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/358) | 排放因子说明写上公告发布日期 | `5f9da757` | B2-D5-1-3。日期用已有的 2025-12-31。 |
| [#359](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/359) | EnergyIQ 来源格式检查通过后仍写待审核 | `2b6c95f7` | REQ-E20。英文不再写 Verified。 |
| [#360](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/360) | 结果页缺数时不写成 0、NaN 或 8% 折现率 | `32fc278f` | B2-E05-10。折现率只显示结果里的数。 |
| [#361](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/361) | EnergyIQ 没有排放因子时不写截至日期 | `4c8e0872` | REQ-E21。不使用国内省级因子。 |
| [#362](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/362) | 国内财务和测算页不再预填样例电价或辐照 | `fedb6063` | B2-E05-01。样例数字没有出处，已去掉。 |
| [#363](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/363) | EnergyIQ 财务页不再预填价格、税率或容量因子 | `cc8376b6` | B2-D5-2-2。样例数字没有出处，已去掉。 |
| [#364](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/364) | 结果页和测算书不再把减排量换算成植树株数 | `4787c897` | B2-E05-06。22 千克没有出处。二氧化碳仍用公告因子。 |
| [#365](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/365) | EnergyIQ 抵免计算不再默认采用 30% | `692b7c1b` | REQ-E10。来源见抵免冲突文件，不选定胜出规则。 |
| [#366](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/366) | 政策检索不预填截至日期，时效页不写达标 | `e8bf72fd` | REQ-E10。写死的日期和达标状态没有检查记录。 |
| [#367](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/367) | EnergyIQ 清洗页不再预填污损率、费用和收益 | `b7959eb7` | B2-D5-6-1。0.003、1200、18000 没有出处。 |
| [#368](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/368) | 国内报告不写未附公报的全国新增装机 | `03e06f3f` | B2-D5-1-2。200GW 和 70GW 没有公报文号。 |
| [#369](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/369) | EnergyIQ 报告不写没有统计公报的全国装机 | `24f06138` | B2-D5-1-2。不补一个替代装机数。 |
| [#370](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/370) | 可行性报告的 PDF 使用与 Word 相同的章节 | `bf54c11b` | REQ-D3-17。没有设备清单或分年序列时不补示例。 |
| [#371](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/371) | EnergyIQ 告警页读取政策、项目和电价三段 | `6596712c` | B2-D5-4-2。电价段没有数据源时不列价格告警。 |
| [#372](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/372) | 停机损失改为只按调用方给出的系数和电价计算 | `ceee281d` | B2-D5-6-2。不再用 0.35 或每天 4.5 小时。 |
| [#373](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/373) | EnergyIQ 回答不给外部基准分数 | `77d35cad` | REQ-E18。没有基准配置，分数为空。 |
| [#374](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/374) | 清洗建议改为只按给出的污损率和费用计算 | `99e24388` | B2-D5-6-1。缺数时不判断该不该洗。 |
| [#375](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/375) | EnergyIQ 项目列表改为读取已保存的项目 | `e018dec8` | B2-D5-12.2。没有收益率时显示未计算。 |
| [#376](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/376) | 视频缺少字幕或使用授权时不播放 | `e0bdab4e` | REQ-D3-09。不补授权文本。 |
| [#377](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/377) | EnergyIQ 并网队列未接通时不写成没有项目在排队 | `e95e038a` | B2-D5-12.2D。不编排队位置。 |
| [#378](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/378) | 工具执行收成一个入口，风功率密度不再直接立方 | `e70e590d` | B2-D5-18T。瑞利分布 k=2。 |
| [#379](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/379) | EnergyIQ 政策列表未接通时不写成没有新政策 | `1f24066f` | B2-D5-1-4。不编监管条目。 |
| [#380](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/380) | 会员年费和月费改为只读权益注册表 | `9e66001f` | REQ-D3-06。不改注册表里的金额。 |
| [#381](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/381) | EnergyIQ 生成报告改为提交接口接受的类型和项目编号 | `3ad9a079` | B2-D5-S1-12。去掉幻灯片和未支持的类型。 |
| [#382](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/382) | 合规报告的办理周期改为未记录 | `bd76ea69` | B2-D5-17D。去掉没有出处的 T+ 月数。 |
| [#383](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/383) | EnergyIQ 风资源页显示接口返回的功率密度算法 | `259a354b` | REQ-E02。不在手机上另写公式。 |
| [#384](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/384) | IV 偏差改为只在给出铭牌和测试条件时计算 | `64f95e88` | B2-D5-6-1M。不再用 0.95 反推铭牌。 |
| [#385](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/385) | 资料刷新状态保持待审核，并且不写入知识库 | `c58a8072` | REQ-E19 EnergyIQ。审核人留空。 |
| [#386](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/386) | 提醒接口按版本返回中文或英文 | `6750023b` | REQ-D3-04。电价提醒仍然不生成。 |
| [#387](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/387) | EnergyIQ 停机损失不再代入系数和电价 | `a5d6fd0f` | B2-D5-6-2。输入留空。 |
| [#388](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/388) | 国内资料刷新页保持待审核 | `9d583866` | REQ-E19。接口与 #385 相同。 |
| [#389](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/389) | EnergyIQ 周报对账只公布待审核条数 | `e69413a2` | B2-D5-1-6。不回传因子摘录。 |
| [#390](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/390) | 国内周报对账页保持待审核 | `4f99ad08` | B2-D5-1-6。接口与 #389 相同。 |
| [#391](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/391) | EnergyIQ 技能结果不附外部分数 | `9af64eb6` | B2-D5-18-1。文献保留原条目。 |
| [#392](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/392) | 国内提醒页分开显示政策、项目和电价三段 | `36d0ad21` | B2-D5-4-2。电价段不列价格。 |
| [#393](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/393) | EnergyIQ 自动补充保持关闭 | `4a46a5d9` | B2-D5-7-4。定时任务只出报告。 |
| [#394](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/394) | 国内自动补充页保持关闭 | `bbce72e3` | B2-D5-7-4。接口与 #393 相同。 |
| [#395](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/395) | 国内技能目录不附外部分数 | `4d107ae4` | B2-D5-18-1。审核人留空。 |
| [#396](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/396) | EnergyIQ 市场包页面只展示静态英文包 | `9fcf542a` | REQ-E25。包内没有价格。 |
| [#397](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/397) | 国内政策页写明没有政策动态数据源 | `7a9e49e8` | B2-D5-1-4。未接通时不列条目。 |
| [#398](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/398) | EnergyIQ 资源对比缺测时不显示空值 | `c97346b4` | B2-D5-1-5。不写误差上限。 |
| [#399](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/399) | 国内生成报告只提交接口接受的类型 | `597a8e9b` | B2-D5-S1-12。请求不带电价。 |
| [#400](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/400) | EnergyIQ 开放接口页写明未配置 | `e5cc87c9` | B17-002。不发放演示密钥。 |
| [#401](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/401) | 开放接口文档去掉演示密钥和未挂载地址 | `33b01077` | B17-002 国内版。只留已挂载的项目读取接口。 |
| [#402](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/402) | Stripe 未配置时不创建结账 | `bc6cd200` | B18-005。不填价格编号。 |
| [#403](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/403) | 备案号只读环境变量，空则显示未配置 | `4218eae9` | B2-D5-12.1D。不写号码。 |
| [#404](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/404) | EnergyIQ 缺排放因子时不算减排 | `9d29824a` | B2-D5-1-3。不代入分省因子。 |
| [#405](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/405) | 没有月风速时不把风资源分成 1 级 | `b7adf9e5` | B2-D5-1-5 国内版。瑞利因子仍用 6/π。 |
| [#406](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/406) | 资源分级不再附带没有出处的分数 | `e083872a` | 等级字母保留。不新关一条未实施编号。 |
| [#407](https://github.com/feifeizhao25-ship-it/energy-intelligence/pull/407) | EnergyIQ 源码没有第二套工具执行器 | `e11e5015` | B2-D5-18T。国内第二套在未合并的 #378。 |

本轮 #386 到 #390。全表当时 204 行：已实现 121，部分实现 13，未实施 70。

本轮 #391 到 #395。全表当时 204 行：已实现 126，部分实现 13，未实施 65。

本轮 #396 到 #400。全表当时 204 行：已实现 131，部分实现 13，未实施 60。

本轮 #401 到 #404。全表当时 204 行：已实现 135，部分实现 13，未实施 56。

计数口径见下文。全表 204 行：已实现 137，部分实现 9，未实施 3，待拍板 19，需真机 8，需真人验收 7，需线上验收 6，历史或其他仓库 15。#407 关闭 EnergyIQ B2-D5-18T。#405、#406 不新关未实施编号。待拍板、需真机、需真人验收、需线上验收、历史或其他仓库不再计入部分实现。

本轮 #408、#409。全表 204 行：已实现 139，部分实现 10，未实施 0，待拍板 19，需真机 8，需真人验收 7，需线上验收 6，历史或其他仓库 15。#408 的语言扫描通过后，国内 REQ-E24 和 B2-D5-4-1 记已实现。#409 只列出公式、出处和测试，REQ-D3-01 仍不宣称全部已核对。九条部分实现都不是只缺一段可写完的代码：XG-能1 的网页一半依赖未合并的 #279；B2-E15-D04 的现金流缺项依赖未合并的 #349；B2-D5-1-5 的空月份分级在未合并的 #405。其余是真机复测、厂商曲线、支付标识、认证或不能删的数据。

#271 追加提交 `0b8f3fb2`，#272 `fd9665c4`，#273 `9dd0d4e5` 后因覆盖率门禁失败又追加 `c1412477`，#274 `3e835ae9`，#275 `44b6b8ae`。除 `c1412477` 外都是拣入 #276 的依赖修复。

CI 抽样（2026-12-06）：#271–#282 里只有 #273 的 Coverage Gate 失败，原因是同义词把「火星光伏」这类问题的覆盖率抬过 0.42。`c1412477` 改为同义词只加分，覆盖率仍按问句原词，并跑过库外问题与同义词测试。#279–#282 当时还没有检查记录。其余失败数为 0，多数仍在排队。

2026-12-07：#325 的 Mobile Quality 五项都通过。#323 和 #324 只改了 web-global，基线不是 main，现有工作流没有匹配的检查。

地图五项：#300 项目和电站分布，#301 区域着色，#303 资源图层，#304 政策按地区，#302 项目详情位置图（测试修复 `6ba87d60`）。国际版地图是 #306。EnergyIQ 默认 DeepSeek 是 #305。真机缺陷：财务 #307，断网注册 #308，模型不可用 #309，湍流 #310，Open-Meteo #311，鉴权语言 #312，品牌 #313，根页面返回 #314。键盘完成是 #297。冷启动令牌是 #295。本轮没有再单独等 CI。

P3 其余：用户功能见 #284、#285。AI 见 #286、#289，以及本轮 #315 生成标识、#316 来源待审核、#317 先白话后术语。会员见 #287 与 #290；配额执行已在 test_entitlements.py，本轮没有新开会员 PR，也没有改档位数字。内容库见 #288、#291 与 #319。EnergyIQ 语音见 #318，供应商仍待拍板。真人验收、WCAG 认证、分发账号数量只列出。平台和其余语言、安全条目还没改。

CI 再抽样：#273、#283 当时检查都在排队，没有失败项。#273 的覆盖率修复 `c1412477` 还没出结论。

## 批次
- P0：7 条。已改 6（能1 网页兜底、能2、能4、智2、智4、智6 手机单源）。main 已无缺口 1（智5）。能1 后端精确匹配仍在待验证清单，不改。
- P1：3 条加端间同步 2 项。已改 3（国际权益表、iOS 底图、国际模型开关）。main 已有设置入口 1。待拍板不改 1（腾讯配额）。
- P2：5 条。已改 4（能14、能15 时效说明、能20 不预填、智13 手机单位）。智11 能在代码里收的图表空态和手机账单排版已改；401/404 文案和水合日期此前已在 main，真机与线上部分不改代码。
- P3：187 条。用户功能、AI、会员、内容库已各有可见缺口的 PR（#284–#291，国内和 EnergyIQ 分开）。真人验收、WCAG 认证和分发账号数量只列出。语言、安全、平台、语音等其余类未改。不新写价格、配额、席位人数或审核人。

## 待主人拍板
- 国际档位名、美元价格、配额数字、在售档位、`INTL_ENTITLEMENTS_ENABLED`
- EnergyIQ 网页以 web-global 还是 runtime/web-int 为准
- 审图号 `MAP_APPROVAL_NO`、腾讯地图配额
- 国内所得税率 `FINANCE_CN_TAX_RATE`（空则按 0 计算并注明待拍板，不套用美国默认税率）
- 国际对话默认已拍板为 DeepSeek（2026-12-07）。语音供应商和日成本上限金额仍待拍板
- 31 省代理购电价、分时时段、136 号文省级方案（未核实的不预填，本轮不编造）
- 开放接口密钥不入库。文档不写演示密钥。若以后启用，由主人填写，空则不发放（#401）
- 政策数据源 `NENGJIAN_POLICY_DB`、`NENGJIAN_POLICY_FIXTURE`、`CRAWLER_CONTACT_EMAIL`。未配置时不抓取、不发布新政策
- Stripe `STRIPE_SECRET_KEY`、`STRIPE_PRO_PRICE_ID`、`STRIPE_ENTERPRISE_PRICE_ID` 留空。未配齐时不创建结账，不填价格（#402）
- 备案号 `FILING_RECORD_NO` 留空则隐私页显示未配置（#403）
- 政策审核人、演示画像是否删除、席位人数、法律正文、文化适配口径仍不填写
- 资源接口不再附带没有出处的 0 到 100 分（#406），不另定一个分数
- 输出准确性清单（#409）里没有出处的计算：写死的 0.4 元/kWh、电池效率示例 25.8%、诊断概率 0.95、等效满发小时简化式、散射比系数、组件单价、默认风能利用系数 0.45。不改这些数，不填六省电价

## 计数口径
状态按下面的顺序归类，先碰到的为准。待拍板、需真机、需真人验收、需线上验收、历史或其他仓库单独计数，不算部分实现。部分实现只留给代码已经做了一部分、剩下仍是代码缺口的行。

1. 状态以「未实施」开头：未实施。
2. 含「待拍板」：待拍板。
3. 含「需真人」：需真人验收。
4. 含「需真机」：需真机。
5. 含「需线上」：需线上验收。
6. 含「历史」或「其他产品」或「其他仓库」或「不作为现行」：历史或其他仓库。
7. 以「部分实现」开头，或含「未对账」「未宣称」「待验证」「不是认证」「未删」「支付标识未改」：部分实现。
8. 其余：已实现。

## 逐条
| 批次 | 编号 | 产品 | 状态 | PR | 提交 | 说明 |
|---|---|---|---|---|---|---|
| 端间同步 | 3d62cc2 | 新能源智库 iOS | 已实现 | 271 | `6ccb41b5` | ios-cn 资源页接入国内底图。审图号空则显示「审图号未配置」。EnergyIQ 不接国内底图。 |
| 端间同步 | f0569af | 新能源智库 iOS / EnergyIQ | main 已无此问题 | 271 | `6ccb41b5` | ios-cn 标题行原本就有设置按钮。本 PR 只补测试键。android-global 与 ios-global 的设置按钮也已在 main。 |
| P0 | XG-能4 | 新能源智库 | 已实现 | 274 | 477f4cf8 | 安卓/iOS 光伏结果展示三套收益率；网页预览标明不是三套口径。后端公式原本已分开，测试锁定 irr 与 equity_irr 不同，且国内假设不含投资税收抵免字样。 |
| P0 | XG-能2 | 新能源智库 | 已实现 | 273 | 8d9cd608 | 检索结果附已入库条款；同义词只加分，覆盖率仍按原词。未入库条文不补写。覆盖率门禁失败后的修正是 `c1412477`。 |
| P0 | XG-能1 | 新能源智库 | 部分实现：网页兜底已改，后端精确匹配仍待验证。 | 279 | `ffc0d229` | 后端已有 exact_name_match，测试在 test_rag_exact_name_boost_20261123.py。网页一半依赖未合并的 #279，不重做。没有新的代码缺口。 |
| P0 | XG-智6 | EnergyIQ | 手机运行时已改为只读接口 | 283 | `91f1c048` | 网页冲突条目已在 main，不改。android-global/ios-global 产品页不再在接口失败时读打包 JSON，失败显示加载失败。 |
| P0 | XG-智5 | EnergyIQ | main 已无此问题 | — | — | financial_utils.py _assumption_lines 已写折现率、税率、MACRS/直线折旧、ITC 基数调减、风电 PTC，并分开三套 IRR。本轮先核未改公式。 |
| P0 | XG-智4 | EnergyIQ | 已实现 | 277 | `c2c499d9` | 没有快照时也调用 evaluate_power_project。已有快照仍原样复用。 |
| P0 | XG-智2 | EnergyIQ | 已实现 | 280 | `c7daa3d3` | web-int 删掉「SSO 未上线」。web-global 原本没有这句，测试禁止它再出现。哪套网页为准仍待拍板。 |
| P1 | U-能-MAP | 新能源智库 | 待拍板。腾讯地理编码配额不填写。 | — | — | 底图代码已在 main。配额与密钥不在本轮填写。 |
| P1 | U-智-ENT1 | EnergyIQ | 已实现结构，默认关闭 | 272 | 41efcca6 | 新增 entitlements_intl.json。名称、美元价格、配额为 null。INTL_ENTITLEMENTS_ENABLED 默认 0。 |
| P1 | U-智-MODEL | EnergyIQ | 已实现开关，默认关闭 | 282 | `2222a204` | 不绑定供应商，不填金额。开关关闭时国际模型调用直接拒绝。 |
| P2 | XG-能20 | 新能源智库 | 已实现不预填 | 281 | `3be55b7f` | 31 省都在表里，价格为空，状态「待核实」，用户自己填写。没有编造电价。 |
| P2 | XG-能15 | 新能源智库 | 已实现界面说明 | 283 | `91f1c048` | 安卓/iOS 资料卡片和详情，以及网页助手引用，写出在复核期内、接近复核期限、已超过复核期限。未知状态留空。后端条目待验证清单不改。 |
| P2 | XG-能14 | 新能源智库 | 已实现 | 274 | 477f4cf8 | solar.ts / wind.ts 收不回时返回空。手机光伏结果空回收期显示「寿命期内无法回收」。后端原本返回空。 |
| P2 | XG-智13 | EnergyIQ | 部分实现：手机单位已实现，网页待验证。 | 283 | `91f1c048` | 网页冲突条目已在 main。手机失败时不再读打包 JSON。没有新的代码缺口。 |
| P2 | XG-智11 | EnergyIQ | 部分实现：代码里能收的已改，真机复测未做。 | 283 | `91f1c048` | 404/401 文案和账单排版已改。剩下是真机与线上复测，不开代码 PR。 |
| P3 | REQ-E02 | 新能源智库 | 部分实现：已补通用曲线，未对账厂商机型。 | 284 | `fce8dc0f` | 没有厂商曲线，不写误差小于 3%，也不另造一条曲线。 |
| P3 | REQ-E06 | 新能源智库 | 已补已保存字段对比 | 285 | `e8a4bb6f` | 不足两条记录时不展示收益率或投资额。 |
| P3 | REQ-E07 | 新能源智库 | 已补资源字段展示 | 284 | `fce8dc0f` | iOS 资源模型补读 mean_speed、风功率密度和月序列。国内光伏、风电响应带上排放因子说明和通用容量因子。 |
| P3 | REQ-E11 | 新能源智库 | 无权威来源时待审核 | 285 | `e8a4bb6f` | 没有 authoritative 标记时不展开正文，并写明待审核。 |
| P3 | REQ-E20 | 新能源智库 | 来源格式已检查，待审核 | 356 | `2935ab65` | 格式检查通过也不能当作结论。缺状态仍是待核验。 |
| P3 | REQ-E21 | 新能源智库 | 已补界面说明 | 284 | `fce8dc0f` | 数字仍从已有省级表读取。安卓、iOS 资源页展示说明。网页测算结果页原来已有。 |
| P3 | REQ-E22 | 新能源智库 | 标题和加粗按文字显示 | 325 | `5dcd26f5` | 公式写成「公式：」，不画图形。 |
| P3 | REQ-E23 | 新能源智库 | 登录后不使用演示人设 | — | — | 工作台已改走本人会话。见 personal-summary.test.ts。演示路由仍可点名打开，不作为默认。 |
| P3 | REQ-E32 | 新能源智库 | 不展示未配置的奖励 | 333 | `a5615cb4` | 成就页仍跳回工作台。邀请文案不再写会员天数或返现。 |
| P3 | REQ-E33 | 新能源智库 | 离线不缓存未审核正文 | 285 | `e8a4bb6f` | 离线页和 Service Worker 不再留下论文和政策正文。 |
| P3 | REQ-E34 | 新能源智库 | 部分实现：可见品牌已改，支付标识未改。 | 284 | `fce8dc0f` | 没有真实支付渠道，不新编支付标识，也不改价格。 |
| P3 | REQ-D3-02 | 新能源智库 | 文化适配口径待拍板 | — | — | 不代定界面习惯。 |
| P3 | REQ-D3-08 | 新能源智库 | 已补五种时间里缺的三项 | 284 | `fce8dc0f` | 卡片补生效、失效、记录中的复核日。复核日注明不是人工审核。发布和检索原来就有。 |
| P3 | REQ-D3-14 | 新能源智库 | 部分实现：检索框已自查，不是认证。 | — | — | 自查不是 WCAG 认证。不能用代码收成认证。 |
| P3 | REQ-D3-19 | 新能源智库 | 需真人验收。连续使用记录不能用代码代替。 | — | — | 不编造用户验收记录。 |
| P3 | REQ-R5X-3 | 新能源智库 | 部分实现：开关默认隐藏，数据未删。 | — | — | 不删除已有数据，没有可补的代码。 |
| P3 | REQ-R5X-7 | 新能源智库 | 待拍板。分发账号数字不填写。 | — | — | 10/30/100 与 Business 档不在本轮填写。 |
| P3 | B2-E05-02 | 新能源智库 | 角色说明默认关闭 | 285 | `e8a4bb6f` | 打开后才按政府/园区、EPC/设计院等给一句说明。关闭时是通用工作台。 |
| P3 | B2-D5-1-3 | 新能源智库 | 说明带上公告发布日期 | 358 | `5f9da757` | 省级因子仍是公告里的 30 个。未收录的省回落全国平均。 |
| P3 | B2-D5-1-5 | 新能源智库 | 部分实现：已补通用曲线，未宣称误差小于 3%。 | 284 | `fce8dc0f` | 没有 windpowerlib 对账数据，不宣称误差小于 3%。空月份分级在未合并的 #405，不重做。 |
| P3 | B2-D5-3-1 | 新能源智库 | 白话在结论下，术语在括号里 | 317 | `8b78991e` | 专业风格的 glossary 仍为空。plain_terms 给出白话。 |
| P3 | B2-D5-13-1 | 新能源智库 | 演示画像去留待拍板 | — | — | chen_xin 等种子不在本轮删除。 |
| P3 | B2-D5-19-1 | 新能源智库 | 需真人验收，不改代码 | — | — | 5×7 设计记录不能用代码代替。 |
| P3 | B2-D5-O-2 | 新能源智库 | 手机展示层已补 | 284 | `fce8dc0f` | 后端和网页原来已拦截。手机回答再拦建议投资、值得投资、稳赚、保证收益、保本承诺。免责声明放行。#327 锁住流式、JSON 和检索问答三条。 |
| P3 | B2-D5-O-5 | 新能源智库 | 成本上限金额待拍板 | — | — | 不填写日成本或月成本上限。 |
| P3 | B2-D5-19P | 新能源智库 | 需真人验收。现有内容是演示步骤。 | 285 | `e8a4bb6f` | 演示步骤不是真人记录。 |
| P3 | B17-003 | 新能源智库 | 历史总结，不作为现行验收，不改代码 | — | — | 运维完成总结不是现行缺口。 |
| P3 | REQ-E08 | 新能源智库 | 先检索再按 [S1] 引用 | 329 | `98234df8` | 提示先写入检索记录。依据只保留回答引用的那条。 |
| P3 | REQ-E18 | 新能源智库 | 默认不打分 | 286 | `947c2abf` | 外部基准关闭时不给分数。打开但未配置基准时也不给分数。 |
| P3 | REQ-E19 | 新能源智库 | 资料刷新页保持待审核且不写入知识库 | 388 | `9d583866` | 审核人留空。接口与 #385 相同。未接通时页面写明未接通。 |
| P3 | REQ-E29 | 新能源智库 | 评级不可用且没有分数 | — | — | 见 test_en_a3.py。status 为 not_available，score 为空。不编分数。 |
| P3 | REQ-D3-11 | 新能源智库 | 待拍板。场景矩阵的格子没有留下。 | — | — | eval_scenarios.py 有 32 个离线场景。不代编完整的场景×技能×语料表。 |
| P3 | REQ-D3-13 | 新能源智库 | 可删除个性化记忆 | 326 | `0297d455` | 建议仍写原因。不再推荐沿用资料库。删除不清账号。EnergyIQ 四端同一改动。 |
| P3 | REQ-D3-17 | 新能源智库 | PDF 与 Word 使用同一套章节 | 370 | `bf54c11b` | 可行性报告补上项目目标、资源分节和前 10 年现金流。没有设备清单时不补示例。 |
| P3 | REQ-D3-19-E | 新能源智库 | 五类用户主卡待拍板 | — | — | 不把演示画像写成当前用户。 |
| P3 | B2-R1007-5 | 新能源智库 | 缺项不补样例电价 | 349 | `0eeea50b` | 缺投资、电价或发电量时不计算收益率。附录缺项写未填写。 |
| P3 | B2-E05-04 | 新能源智库 | 英文首页资源已删除 | — | — | en.json、InternationalLanding、LanguageSwitcher 不在国内树。测试见 runtime/web/src/app/domestic-only.test.ts。 |
| P3 | B2-E05-07 | 新能源智库 | 本周检查未记录时不写日期 | 337 | `400338f3` | 截至日期仍按原表。超过 7 天才说明上次记录已过期。 |
| P3 | B2-E05-08 | 新能源智库 | 审图号待拍板 | — | — | MAP_APPROVAL_NO 留空。不写审图号。 |
| P3 | B2-E05-09 | 新能源智库 | 工具目录与执行分支一致 | — | — | 见 tool-catalog.test.ts。声明的工具都有执行分支，执行分支都在目录里。本轮未新开 PR。 |
| P3 | B2-D5-1-4 | 新能源智库 | 政策页写明没有政策动态数据源 | 397 | `7a9e49e8` | 未接通时不列条目。文号检索仍在。不填电价。 |
| P3 | B2-D5-7-4 | 新能源智库 | 自动补充页保持关闭且不写入知识库 | 394 | `bbce72e3` | 英文说明不进国内页。接口与 #393 相同。审核人留空。 |
| P3 | B2-D5-8-3 | 新能源智库 | 已显示数据截至 | 286 | `947c2abf` | 日期只复制来源上已有的日期。没有日期时说明未标注。 |
| P3 | B2-D5-9-1 | 新能源智库 | 标题和加粗按文字显示 | 325 | `5dcd26f5` | 与 REQ-E22 同一改动。 |
| P3 | B2-D5-18-1 | 新能源智库 | 技能目录不附外部打分 | 395 | `4d107ae4` | 没有审核登记时审核状态仍是未审核。不新写文献。 |
| P3 | B2-D5-6-1M | 新能源智库 | IV 偏差只在给出铭牌和测试条件时计算 | 384 | `64f95e88` | 不再把实测值除以 0.95 当成铭牌，也不把现场温度和辐照默认成标准测试条件。 |
| P3 | B2-D5-17D | 新能源智库 | 办理周期写未记录 | 382 | `bd76ea69` | T+3 月等到 T+8 月没有主管部门出处。Word 和 PDF 都改。 |
| P3 | B2-D5-18T | 新能源智库 | 工具只留一个执行入口，风功率密度用瑞利分布 | 378 | `e70e590d` | GB/T 18710-2002 附录 B 不用年平均风速直接立方。k=2。不宣称误差小于 3%。 |
| P3 | B2-E15-D04 | 新能源智库 | 部分实现：令牌类型已校验，现金流缺项在未合并的 #349。 | — | — | 报告目录可配置。现金流缺项依赖未合并的 #349，不重做。 |
| P3 | B10-019 | 新能源智库 | 未登录不展示编造收益率 | 328 | `5fa16eae` | 我的项目、对比和测算结果改为空状态。不删除 web-frontend。 |
| P3 | B12-006 | 新能源智库 | 新登录替换旧会话 | 334 | `093ff8c0` | 邮件登录码只能用一次。刷新令牌不因此失效。 |
| P3 | B16-010 | 新能源智库 | 历史快照，不作为现行验收，不改代码 | — | — | 质量快照不是现行缺口。 |
| P3 | B18-004 | 新能源智库 | 国内报告署名新能源智库 | 351 | `7e6f5170` | 国际市场的产品名函数返回 EnergyIQ。国内模板不混用。 |
| P3 | B18-007 | 新能源智库 | 样例报告标明不是已保存项目 | 335 | `d1b81d77` | 没有改样例里的原有数字。 |
| P3 | REQ-E15 | 新能源智库 | 配额已按注册表执行 | — | — | 见 test_entitlements.py。本轮未新开 PR，未改档位数字。 |
| P3 | REQ-E16 | 新能源智库 | 自助退款默认关闭 | 287 | `2bc92317` | 打开后也只说明规则尚未配置，不写金额。 |
| P3 | REQ-E30 | 新能源智库 | 开发者接口默认关闭 | 287 | `2bc92317` | 未配置合同时不开放。 |
| P3 | REQ-D3-06 | 新能源智库 | 年费和月费只读权益注册表 | 380 | `9e66001f` | 金额仍是注册表里的数。席位和每日次数这次没有改。 |
| P3 | REQ-D3-P | 新能源智库 | 支付与回滚需线上验收，不改代码 | — | — | 不代做真实退款或负载试验。 |
| P3 | REQ-D6-02 | 新能源智库 | 付款闭环需线上验收，不改代码 | — | — | 不代接真实支付。 |
| P3 | REQ-R5X-1 | 新能源智库 | 家庭席位默认关闭，不写人数 | 287 | `2bc92317` | 人数待主人配置。本 PR 不写席位数。 |
| P3 | REQ-R5X-5 | 新能源智库 | 席位数字待拍板 | — | — | 不改 1/1/3/10/10。 |
| P3 | REQ-R5X-6 | 新能源智库 | 属于其他产品仓库，不改代码 | — | — | 见己额度不在本仓改。 |
| P3 | B2-E05-01 | 新能源智库 | 财务和测算页不预填样例数字 | 362 | `fedb6063` | 0.35 元、1456 辐照等没有出处，输入框留空，请求不再代填。 |
| P3 | B2-D5-6-1 | 新能源智库 | 清洗判断只按给出的污损率和费用 | 374 | `99e24388` | 不再用积灰模型或 0.4 元电价。缺数时不判断该不该洗。手机输入框在 #362。 |
| P3 | B2-D5-6-2 | 新能源智库 | 停机损失只按传入系数和电价计算 | 372 | `ceee281d` | 0.35、每天 4.5 小时和两档电价平均值没有出处。缺数时不算。不查六省电价。 |
| P3 | B13-002 | 新能源智库 | 历史方法论，不作为现行验收，不改代码 | — | — | 完成定义文档不是未修缺陷。 |
| P3 | B13-005 | 新能源智库 | 历史索引，不作为现行验收，不改代码 | — | — | 以已批准原文为准。 |
| P3 | B17-001 | 新能源智库 | 历史快照，不作为现行验收，不改代码 | — | — | 二月完成度不是现行验收。 |
| P3 | B17-002 | 新能源智库 | 开放接口文档不写演示密钥 | 401 | `33b01077` | 只保留已挂载的项目读取接口。密钥值留在待拍板清单，不写入仓库。 |
| P3 | B18-006 | 新能源智库 | 没有评估时不评等级 | 354 | `dabeff35` | 不写现成的高、中、低。财务指标旁改为只作对照。 |
| P3 | REQ-E27 | 新能源智库 | 原要求文本未保留，口径待拍板 | — | — | 不根据编号猜测功能。 |
| P3 | REQ-E28 | 新能源智库 | 没有健康分时不显示 0 | 331 | `92628ce4` | 空的 health_score 保持空白。EnergyIQ 的写死分数在 #330。 |
| P3 | REQ-D3-09 | 新能源智库 | 视频缺少字幕或授权时不播放 | 376 | `e0bdab4e` | 地址、字幕和授权说明都要调用方给出。公式显示在 #325。 |
| P3 | REQ-D3-12 | 新能源智库 | 法律文本待拍板 | — | — | 不代写合规条款。 |
| P3 | B2-P1007-5 | 新能源智库 | 模型生成标识不能被限制说明替换 | 315 | `55e00028` | 国际版用英文。model_called 为 false 的节选不标。 |
| P3 | B2-E05-10 | 新能源智库 | 缺数不写成 0 或 NaN | 360 | `32fc278f` | 年发电量缺失时不显示 NaN。折现率没有字段时不写 8%。 |
| P3 | B2-E05-12 | 新能源智库 | 结果页沿用测算结论 | 343 | `d3de9a3e` | 收益率偏低时只建议复核电价与造价。没有区间中值时不编一个收益率。 |
| P3 | B2-E05-13 | 新能源智库 | 需真人验收，不改代码 | — | — | 五人设计旅程不是代码验收。 |
| P3 | B2-D5-S1-12 | 新能源智库 | 生成报告只提交接口接受的类型 | 399 | `597a8e9b` | 需要已保存的项目编号。类型是可行性、测算、合规、ESG，格式是 PDF 或 Word。请求不带电价。 |
| P3 | B2-D5-12.1D | 新能源智库 | 备案号只读配置，空则显示未配置 | 403 | `4218eae9` | 环境变量 `FILING_RECORD_NO`。页面源码不写号码。法律正文没有改。 |
| P3 | B2-E15-D05 | 新能源智库 | 算不出的性能比不写成 0% | 345 | `4e3c0a8e` | 常见区间 70%–90%。超出区间的结果按输入原样列出。PDF 缺字替换仍用已有字体处理。 |
| P3 | B2-E15-D06-11 | 新能源智库 | 线上组合需线上验收，不改代码 | — | — | 不在本轮改部署组合。 |
| P3 | B10-017 | 新能源智库 | 注销清掉个人记录，订单留存 | 332 | `29769451` | 先删报告和测算，再删项目。开票抬头和税号改为已注销。 |
| P3 | B10-021 | 新能源智库 | 上线清单需线上验收，不改代码 | — | — | 不当作一次授权。 |
| P3 | B12-004 | 新能源智库 | 历史补丁说明，不作为现行验收，不改代码 | — | — | 不是当前唯一证据。 |
| P3 | B16-007 | 新能源智库 | 说明只列已挂载接口 | 347 | `7defaac2` | 去掉未挂载的路径。测试对照 OpenAPI。 |
| P3 | B16-009 | 新能源智库 | 文档概念，不作为现行验收，不改代码 | — | — | 护城河自评不是实现授权。 |
| P3 | REQ-E10 | 新能源智库 | 检索不预填日期，时效页为未检查 | 366 | `e8bf72fd` | 2026-10-27 和达标状态没有检查记录，已去掉。六省电价表未改，仍需人工。 |
| P3 | REQ-D3-01 | 新能源智库 | 部分实现：已列公式、出处和测试。缺出处的不在本行宣称已核对。 | 409 | `9cd595e2` | 清单在 docs/output-accuracy.md。补了回收期和风机等级门槛测试。没有出处的计算不改数。 |
| P3 | REQ-D3-07 | 新能源智库 | 空白状态保持待审核 | 288 | `a4a017d1` | 不写成已审核。 |
| P3 | REQ-D6-03 | 新能源智库 | 审核人未配置则名单为空 | 288 | `a4a017d1` | 不新增审核人姓名。 |
| P3 | B2-R1007-6 | 新能源智库 | 政策审核人待拍板 | — | — | 不填写审核人姓名。 |
| P3 | B2-R1013-8 | 新能源智库 | 待拍板。原要求文本未保留。 | — | — | 不根据编号猜测功能。 |
| P3 | B2-E05-03 | 新能源智库 | 结果页指标名来自口径库 | 339 | `96c75c10` | 储能成本没有单独条目时照实说明。 |
| P3 | B2-E05-06 | 新能源智库 | 不换算未注明出处的植树株数 | 364 | `4787c897` | 22 千克没有出处。二氧化碳吨数仍用公告 2025 年第 47 号，发布日期 2025-12-31。 |
| P3 | B2-D5-7-5 | 新能源智库 | 来源默认待审核 | 316 | `63a0e9c2` | 不显示已核验。只有明确已审核才写已审核。 |
| P3 | B2-D5-11-1 | 新能源智库 | 待拍板。场景矩阵的格子没有留下。 | — | — | 不代编完整对照表。 |
| P3 | B2-D5-17-1 | 新能源智库 | 办公导出只保留调用方的行 | 341 | `8e43a015` | 空表不补收益率或收入。 |
| P3 | REQ-E24 | 新能源智库 | 已实现 | 408 | `dcf2d444` | 装好网页依赖后，网页纯净度扫描和国内安卓、iOS 界面扫描都通过。风电页和地图缺密钥说明里的英文已改成中文。 |
| P3 | REQ-E36 | 新能源智库 | 每晚截图需真机，不改代码 | — | — | 语言扫描已在 CI。截图门禁需要真机。 |
| P3 | REQ-D3-04 | 新能源智库 | 提醒接口按版本返回中文或英文 | 386 | `6750023b` | 国内版仍用原来的中文。国际版不再收到中文错误。电价提醒仍然不生成。 |
| P3 | REQ-D3-05 | 新能源智库 | 需线上验收。国际独立站接全后端不在本轮代接。 | — | — | web-int 与 web-global 已经分开。整站接线要在运行环境验收。 |
| P3 | B2-D5-4-1 | 新能源智库 | 已实现 | 408 | `dcf2d444` | 与 REQ-E24 同一扫描。安卓和 iOS 原本通过，网页两处英文残留已改。 |
| P3 | B2-D5-4-2 | 新能源智库 | 提醒页分开显示政策、项目和电价三段 | 392 | `36d0ad21` | 电价段写明没有数据源。不列出价格。六省电价表没有填。 |
| P3 | B2-D5-16-1 | 新能源智库 | 截图门禁需真机，不改代码 | — | — | 语言扫描已在 CI。 |
| P3 | B2-D5-16D | 新能源智库 | 预发账号与截图需真机，不改代码 | — | — | 不创建预发账号。 |
| P3 | REQ-D3-16 | 新能源智库 | 需真人验收，不改代码 | — | — | 5 人 × 7 天不能用代码代替。 |
| P3 | B2-E05-11 | 新能源智库 | 截图基线需真机，不改代码 | — | — | 没有五画像截图基线。 |
| P3 | B16-006 | 新能源智库 | 说明文件改为产品说明 | 322 | `1117f2f3` | 不再是 Flutter 起步模板。 |
| P3 | B18-003 | 新能源智库 | 说明文件改为产品说明 | 321 | `fe1df4be` | 不再是 Flutter 起步模板。 |
| P3 | B18-005 | 新能源智库 | Stripe 线上闭环需线上验收，不改代码 | — | — | 国际版结账空配置见 #402。国内部署指南不代验。 |
| P3 | B2-D5-1-2 | 新能源智库 | 未附公报时不写全国新增装机 | 368 | `03e06f3f` | 200GW 和 70GW 没有公报文号或发布日期。财务表里的 8% 和 0.35 对照未改。 |
| P3 | B2-D5-1-6 | 新能源智库 | 周报对账页保持待审核 | 390 | `4f99ad08` | 不写分数和审核人。英文说明不出现在国内页。接口与 #389 相同。 |
| P3 | XG-能24 | 新能源智库 | 需真机。已有修复待真机复测。 | — | — | 清单里的待验证项本轮不改代码。 |
| P3 | REQ-E02 | EnergyIQ | 风资源页显示接口返回的算法 | 383 | `259a354b` | 算法原文在资源服务的 wpd_method。没有这段说明时不另写公式。厂家曲线未接。 |
| P3 | REQ-E06 | EnergyIQ | 只对比已保存字段 | 320 | `c372c480` | 不足两个项目不展示收益率或电价。 |
| P3 | REQ-E07 | EnergyIQ | 缺测显示 N/A | 344 | `f5589f4e` | Android 与 iOS 太阳能、风能页不再把空读数写成 0。 |
| P3 | REQ-E11 | EnergyIQ | 国际检索不用国内语料填空 | 352 | `7b83c50c` | 没有结果时用英文说明。国内版仍走原语料。 |
| P3 | REQ-E20 | EnergyIQ | 英文标签仍写待审核 | 359 | `2b6c95f7` | Source format checked, pending review. 页面不再写 Verified。 |
| P3 | REQ-E21 | EnergyIQ | 没有因子就不写截至日期 | 361 | `4c8e0872` | 不计算减排量，也不编发布日期。不使用国内省级因子。 |
| P3 | REQ-E22 | EnergyIQ | 标题和加粗按文字显示 | 325 | `5dcd26f5` | 公式写成 Formula，不画图形。 |
| P3 | REQ-E23 | EnergyIQ | 默认使用本人布局 | 323 | `acdbc7cf` | 不默认示例人物。点名的示例才标明不是本人账户。 |
| P3 | REQ-E32 | EnergyIQ | 奖励默认不发放 | 348 | `5c1bc605` | 增长引擎两侧奖励默认 0。调用方未配置时状态为未配置。 |
| P3 | REQ-E33 | EnergyIQ | 断网时不展示本机价格或项目 | 342 | `40778286` | 没有加离线缓存。无障碍认证不在这条里。 |
| P3 | REQ-E34 | EnergyIQ | 可见名称是 EnergyIQ | 313 | `29e8e2cf` | 应用内看得见的名字已改。这一行此前漏记。 |
| P3 | REQ-R5-3 | EnergyIQ | 没有美元价格时不写周期 | 355 | `b687e489` | 未发布价格不写每年、税前。用量未载入时不显示 0/5。 |
| P3 | B2-D5-1-3 | EnergyIQ | 缺排放因子时不算减排 | 404 | `9d29824a` | 只乘调用方给出的因子。不代入 0.5306，也不做分省表。 |
| P3 | B2-D5-1-5 | EnergyIQ | 资源对比缺测时显示不可用 | 398 | `c97346b4` | 没有厂家功率曲线，也不写误差上限。单场址页是 #344 和 #383。 |
| P3 | B2-D5-2-1 | EnergyIQ | 市场包不含价格和法律文本 | 340 | `8d23bc11` | 语言为英文。cookie 横幅关闭。 |
| P3 | B2-D5-2-2 | EnergyIQ | 财务页不预填价格、税率或容量因子 | 363 | `cc8376b6` | 原表只有通用说明。这次去掉没有出处的 80、30、25、0.30、1456 等预填。 |
| P3 | B2-D5-3-1 | EnergyIQ | 白话在结论下，术语在括号里 | 317 | `8b78991e` | 英文白话。专业风格 glossary 仍为空。 |
| P3 | B2-D5-5-1 | EnergyIQ | 页面写明政策正文还没写 | 346 | `babf956c` | 隐私、条款、Cookie 三页不写法律条款或数字。Cookie 法律横幅关闭。 |
| P3 | B2-D5-13-1 | EnergyIQ | 演示画像去留待拍板 | — | — | 不在本轮删除演示画像。 |
| P3 | B2-D5-19-1 | EnergyIQ | 需真人验收，不改代码 | — | — | 5×7 设计记录不能用代码代替。 |
| P3 | B2-D5-O-2 | EnergyIQ | 三处回答都换成说明 | 327 | `928c1388` | 流式、JSON、检索问答。手机和网页展示前再拦建议买入和保证收益。 |
| P3 | B2-D5-O-5 | EnergyIQ | 成本上限金额待拍板 | — | — | 不填写美元预算上限。 |
| P3 | B2-D5-19P | EnergyIQ | 需真人验收，不改代码 | — | — | 三人旅程不是代码验收。 |
| P3 | B17-003 | EnergyIQ | 历史总结，不作为现行验收，不改代码 | — | — | 运维完成总结不是现行缺口。 |
| P3 | REQ-E08 | EnergyIQ | 先检索再按 [S1] 引用 | 329 | `98234df8` | 与国内版同一测试。英文依据只保留被引用的记录。 |
| P3 | REQ-E18 | EnergyIQ | 没有基准时不打分 | 373 | `77d35cad` | 分数字段为空。中文说明在 #286，本 PR 用单独文件。 |
| P3 | REQ-E19 | EnergyIQ | 刷新状态保持待审核且不写入知识库 | 385 | `c58a8072` | 审核人留空。国内版同一编号仍未实施，没有国内页面。国内版调用时用中文说明。 |
| P3 | REQ-E29 | EnergyIQ | 评级不可用且没有分数 | — | — | 与国内版同一路由。见 test_en_a3.py。不编分数。 |
| P3 | B2-D5-1-4 | EnergyIQ | 政策列表未接通时不编条目 | 379 | `1f24066f` | 接口写明没有政策数据源。页面不再说还没有新政策。 |
| P3 | B2-D5-7-4 | EnergyIQ | 自动补充保持关闭且不写入知识库 | 393 | `4a46a5d9` | 定时任务只出报告。审核人留空。国内页是 #394。 |
| P3 | B2-D5-8-3 | EnergyIQ | 已显示 Data as of | 289 | `71595e00` | 英文界面。没有日期时说明未标注。 |
| P3 | B2-D5-9-1 | EnergyIQ | 标题和加粗按文字显示 | 325 | `5dcd26f5` | 与 REQ-E22 同一改动。 |
| P3 | B2-D5-18-1 | EnergyIQ | 技能结果不附外部打分 | 391 | `9af64eb6` | 文献保留目录里已有的条目。传入的分数被清掉。国内目录是 #395。 |
| P3 | B2-D5-12.2D | EnergyIQ | 并网队列未接通时不编位置 | 377 | `e95e038a` | 接口写明没有队列数据源。页面不再说项目都没有在排队。 |
| P3 | B2-D5-18T | EnergyIQ | 国际版源码没有第二套执行器 | 407 | `e11e5015` | 四棵国际版源码树没有另一套 executeTool，也没有 mean_speed ** 3。国内网页那套在未合并的 #378。 |
| P3 | B12-006 | EnergyIQ | 新登录替换旧会话 | 334 | `093ff8c0` | 与国内版同一登录接口。 |
| P3 | B16-010 | EnergyIQ | 历史快照，不作为现行验收，不改代码 | — | — | 质量快照不是现行缺口。 |
| P3 | B18-004 | EnergyIQ | 封面写 EnergyIQ | 353 | `bb01fff9` | PDF 和 Word 作者同为 EnergyIQ。不写国内产品名。 |
| P3 | B18-007 | EnergyIQ | 样例报告用英文标明不是已保存项目 | 338 | `7d650922` | 英文报告不写中文样例句。 |
| P3 | REQ-E15 | EnergyIQ | 配额已按注册表执行 | — | — | 见 test_entitlements.py。本轮未新开 PR，未改档位数字。 |
| P3 | REQ-E16 | EnergyIQ | 自助退款说明为未开放 | 290 | `90209582` | 不写金额。 |
| P3 | REQ-E30 | EnergyIQ | 开发者接口说明为未开放 | 290 | `90209582` | 不写合同数字。 |
| P3 | B2-D5-6-1 | EnergyIQ | 清洗页不预填污损率、费用和收益 | 367 | `b7959eb7` | 0.003、1200、18000 没有出处。缺数时不计算。国内版清洗页在 #362。 |
| P3 | B2-D5-6-2 | EnergyIQ | 停机损失只按传入的容量、小时、系数和电价计算 | 387 | `a5d6fd0f` | 输入为空。不代入 0.35 或每天 4.5 小时。国内网页同一编号是 #372。 |
| P3 | B13-005 | EnergyIQ | 历史索引，不作为现行验收，不改代码 | — | — | 以已批准原文为准。 |
| P3 | B17-001 | EnergyIQ | 历史快照，不作为现行验收，不改代码 | — | — | 二月完成度不是现行验收。 |
| P3 | B17-002 | EnergyIQ | 开放接口页写明未配置 | 400 | `e5cc87c9` | 不发放演示密钥，不列出未挂载的地址。国内开放接口文档未改。 |
| P3 | B18-006 | EnergyIQ | 缺涨幅写成 Not provided | 350 | `f9b0e025` | 不把缺省涨幅写成 2% 或 2.5%。给出的比率仍原样显示。 |
| P3 | REQ-E24 | EnergyIQ | 历史或其他仓库。这条写的是国内版全中文。 | — | — | 国际版不代做国内语言要求。 |
| P3 | REQ-E25 | EnergyIQ | 市场包页面只展示静态英文包 | 396 | `9fcf542a` | 语言为英文。Cookie 横幅关闭。包内没有价格和法律正文。#340 先去掉了包里的价格。 |
| P3 | REQ-E36 | EnergyIQ | 每晚截图需真机，不改代码 | — | — | 语言扫描已在 CI。截图门禁需要真机。 |
| P3 | B2-D5-4-1 | EnergyIQ | 历史或其他仓库。这条是国内语言要求。 | — | — | 国内无英文残留记在国内版。 |
| P3 | B2-D5-4-2 | EnergyIQ | 告警页读取政策、项目和电价三段 | 371 | `6596712c` | 接口不是平铺列表。电价段没有数据源时用英文说明，不列价格告警。 |
| P3 | B2-D5-16-1 | EnergyIQ | 截图门禁需真机，不改代码 | — | — | 语言扫描已在 CI。 |
| P3 | B2-D5-16D | EnergyIQ | 预发账号与截图需真机，不改代码 | — | — | 不创建预发账号。 |
| P3 | REQ-E26 | EnergyIQ | 原要求文本未保留，口径待拍板 | — | — | 不根据编号猜测功能。 |
| P3 | REQ-E27 | EnergyIQ | 原要求文本未保留，口径待拍板 | — | — | 不根据编号猜测功能。 |
| P3 | REQ-E28 | EnergyIQ | 没有读数时不显示健康分 | 330 | `634740dd` | 去掉写死的 84 分和故障。国内版运维页不在本 PR。 |
| P3 | B2-D5-12.2 | EnergyIQ | 项目列表读取已保存项目 | 375 | `e018dec8` | 接口没有收益率和度电成本时显示未计算。不再用 15% 标成更好。 |
| P3 | B2-D5-S1-12 | EnergyIQ | 生成报告按接口字段提交 | 381 | `3ad9a079` | 需要已保存的项目编号。类型是可行性、测算、合规、ESG，格式是 PDF 或 Word。 |
| P3 | B16-007 | EnergyIQ | 说明只列已挂载接口 | 347 | `7defaac2` | 与国内版同一份后端说明。清单对照 OpenAPI。 |
| P3 | B16-009 | EnergyIQ | 文档概念，不作为现行验收，不改代码 | — | — | 护城河自评不是实现授权。 |
| P3 | REQ-E10 | EnergyIQ | 未选定税率时不算抵免 | 365 | `692b7c1b` | 来源是抵免冲突文件里的国税局页面、Notice 2025-42（2025-08）和 2026-06-16 的二手报道。不选定 6% 或 30%。 |
| P3 | B2-D5-7-5 | EnergyIQ | 来源默认 Pending review | 316 | `63a0e9c2` | 不显示 Verified。只有 Reviewed 才写 Reviewed。 |
| P3 | B2-D5-11-1 | EnergyIQ | 待拍板。场景矩阵的格子没有留下。 | — | — | 不代编完整对照表。 |
| P3 | B2-D5-17-1 | EnergyIQ | 没有行就不生成幻灯片 | 357 | `05659541` | 表格只保留调用方的行。报告页不提供 PPTX。 |
| P3 | B16-006 | EnergyIQ | 说明文件改为 EnergyIQ | 322 | `1117f2f3` | 不再是 Flutter 起步模板。 |
| P3 | B18-003 | EnergyIQ | 说明文件改为 EnergyIQ | 321 | `fe1df4be` | 不再是 Flutter 起步模板。 |
| P3 | B18-005 | EnergyIQ | Stripe 未配置时不创建结账 | 402 | `bc6cd200` | 密钥、价格编号或回跳地址为空就停止。不填写价格。 |
| P3 | B2-D5-1-2 | EnergyIQ | 没有公报时不写全国装机 | 369 | `24f06138` | 市场分析写明没有统计公报。不补装机数。国内版同一编号是 #368。 |
| P3 | B2-D5-1-6 | EnergyIQ | 周报对账只公布待审核条数 | 389 | `e69413a2` | 不写分数，不回传因子摘录。冲突保持未决。国内页是 #390。 |
| P3 | XG-智14 | EnergyIQ | 空偏好不假定角色 | 336 | `4f5a4126` | 四种已保存角色的模块顺序不同。 |

## 失败
没有同一问题连续失败两次。能4 曾尝试在国内假设里加一句「不使用美国投资税收抵免」，与既有测试「假设不得出现投资税收抵免」冲突，已撤回该句，测试通过。

## 需真机或线上验证（不改代码）
实施清单文末「待验证清单」整段保持不改，包括 U-能-COST、XG-能25、XG-能24、XG-能23、XG-能21、XG-能19 至 XG-能3、XG-智12 至 XG-智1 等已合入修复的复测项。
