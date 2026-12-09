# 输出准确性清单（REQ-D3-01）

对照基线 `grok/npm-audit-high-3a0b` 里会算出数字的代码。每条写公式、出处和测试。没有出处的不改成别的数，不填电价，也不把展示分说成标准。本清单不把整条需求收成「已核对」。

## 有出处，测试锁住公式

### 风功率密度

公式：平均风功率密度 \(P = \tfrac{1}{2}\rho c^{3}\Gamma(1+3/k)\)，尺度 \(c = \bar v / \Gamma(1+1/k)\)。只有月平均风速时取威布尔 \(k=2\)（瑞利），\(E[v^{3}] = (6/\pi)\bar v^{3}\)，再对月份平均。空气密度 \(\rho = 1.225\,\mathrm{kg/m^{3}}\)。不用年平均风速直接立方。

出处：GB/T 18710-2002《风电场风能资源评估方法》附录 B。代码写明有逐小时测风时应改按附录 B 式（B1）。

代码：`runtime/backend/app/services/wind_grade_gbt18710.py`，`runtime/backend/app/utils/wind_calculations.py` 的 `weibull_power_density`，`runtime/web/src/lib/resource/wind-grade.ts`。

测试：`runtime/backend/tests/test_wind_grade_gbt18710_20261123.py`。6.5 m/s 约 321 W/m²、3 级；立方因子等于 \(6/\pi\)。

### 风资源等级

50 m 风功率密度查表：1 级小于 200，2 级 200–300，3 级 300–400，4 级 400–500，5 级 500–600，6 级 600–800，7 级至少 800，单位 W/m²。

出处：GB/T 18710-2002 表 4（50 m）。其他高度先按对数律换到 50 m。粗糙度 \(z_0 = 0.03\,\mathrm{m}\) 是代码自定，表 4 没有规定这个数，见文末待拍板。

测试：同上。

### 太阳能资源等级

年水平面总辐照量：A 至少 1750，B 为 1400–1750，C 为 1050–1400，D 小于 1050，单位 kWh/m²。

出处：GB/T 31155-2014《太阳能资源等级 总辐射》。代码注明中国气象局《2025年中国风能太阳能资源年景公报》脚注是同一四档。

代码：`runtime/backend/app/services/solar_grade_gb31155.py`。

测试：`runtime/backend/tests/test_solar_grade_gb31155_20261123.py`。

### 风机功率和空气密度

功率 \(P = \tfrac{1}{2}\rho A v^{3} C_p\)，\(C_p\) 不超过贝茨极限 \(16/27\)。默认 \(C_p = 0.45\) 写的是常见区间，不是某一机型曲线。

空气密度：\(1.225 \times e^{-h/8434} \times 288.15/(273.15+T)\)。

代码：`runtime/backend/app/utils/wind_calculations.py`；网页 `runtime/web/src/lib/calculator/wind.ts` 用同一密度式。通用功率曲线在切入和额定之间按 \(v^{3}\) 增长，额定到切出满发，其余为 0。容量因子是功率曲线乘威布尔密度的数值积分。

测试：`runtime/backend/tests/test_wind_cp_20261015.py`，`runtime/web/src/lib/calculator/wind-cf-1-5.test.ts`。

厂商功率曲线没有接入，不写误差小于 3%。

### 平准化度电成本

\[
\mathrm{LCOE} = \frac{\mathrm{capex} + \sum_{t=1}^{N} \mathrm{opex}/(1+r)^{t}}{\sum_{t=1}^{N} E_{1}(1-d)^{t-1}/(1+r)^{t}}
\]

年末折现，首年不衰减。

出处：代码写明 NREL 简化口径。NREL 原文没有放进仓库。请求没传折现率时默认 \(r = 0.08\)，这是默认假设，不是电价。

代码：`runtime/backend/app/utils/financial_utils.py` 的 `calc_lcoe`；网页 `runtime/web/src/lib/calculator/project-finance.ts` 的 `DEFAULT_DISCOUNT_RATE`。

测试：`runtime/backend/tests/test_finance.py`，`test_finance_lcoe.py`，`test_calc_audit_20261015.py`，`test_skill_notes_20261123.py`。

### 内部收益率和净现值

内部收益率是使现金流净现值为零的折现率。有债务时，项目内部收益率和权益内部收益率分开。净现值按给定折现率折现无杠杆税后现金流。

代码：`financial_utils.py` 的 `solve_irr_rate`、`calc_irr`、`calc_npv`、`evaluate_power_project`。

测试：`runtime/backend/tests/test_irr_oracle_20261015.py`（对照 numpy-financial 夹具），`test_finance.py`，`test_consultation_and_irr.py`。

### 回收期

累计现金流第一次大于零的年份序号。刚好等于零不算回收。第 0 年不计入。始终不大于零则返回空。这是整数年，不是月内插值。

代码：`financial_utils.first_payback_year`。

测试：`runtime/backend/tests/test_output_accuracy_20261209.py`（本清单新增）。此前没有直接测试这个函数。

### 排放因子

减排量（kg）= 发电量（kWh）× 因子。全国电力平均为 0.5306 kgCO₂/kWh（2023 年）。区域和省级表在同一文件。

出处：生态环境部、国家统计局公告 2025 年第 47 号。碳市场配额用的 0.5703 tCO₂/MWh 不用。

代码：`runtime/web/src/lib/standards/emission-factor.ts`。

测试：`emission-factor.test.ts`，`emission-factor-provincial.test.ts`。光伏基准用例用浙江 0.4974。

国际版缺因子时不套省级数，在未合并的 #404，这里不重复改。

### 风机等级（年平均风速）

年平均风速至少 10 m/s 为 I 级，至少 8.5 为 II 级，至少 7.5 为 III 级，否则 S 级。

出处：代码注明 IEC 61400-1:2019 的等级年平均风速。标准 PDF 不在仓库。测试只锁这四个门槛，不表示已经对照纸质原文。

代码：`wind_calculations.iec_wind_class`。

测试：`runtime/backend/tests/test_output_accuracy_20261209.py`。

### 斜面辐照和组件温度

斜面日辐照在 `runtime/web/src/lib/calculator/transposition.ts`。测试 `transposition.test.ts` 用 Duffie & Beckman 表的量级核对赤道春分。

组件温度用 Sandia SAPM。代码写明系数来自 pvlib `temperature.TEMPERATURE_MODEL_PARAMETERS['sapm']`（King 等）。屋顶用 close mount，地面用 open rack。风速缺测时用 1 m/s，并标明是模型缺省。温度系数中值 −0.0034 /°C，代码写明是晶硅典型区间 −0.29% 到 −0.40% 的中值，不是某一型号规格书。

测试：`runtime/web/src/lib/calculator/solar-engine-consistency.test.ts`。

## 没有出处，待主人拍板

下面这些本轮不改数、不换电价、不填六省电价表。

- 国际版 `resource_service._classify_solar` 用 2000 / 1600 / 1200 kWh/m²，和 GB/T 31155 的 1750 / 1400 / 1050 不是同一套。附带的 0–100 分没有标准。未合并的 #406 改为不返回这个分数，这里不重复改。
- `resource_service._classify_wind` 的 400 / 300 / 200 W/m² 与表 4 的 4 / 3 / 2 级下限一致，但 0–100 分的斜率没有标准。国内 `score_50m` 的注释写明分数不是标准内容。
- 散射比注释写 Orgill-Hollands。代码是：清晰度指数 \(k_t \le 0\) 时 0.95；小于 0.21 时 \(1 - 0.09k_t\)；小于 0.80 时 \(1.39 - 1.64k_t\)；否则 0.17。常见 1977 年分段系数与此不同。不另写一组数替换。`cos_z = 0.65` 是注释里的中纬度平均，没有该站太阳高度。
- 最佳倾角 \(|\varphi|\times 0.76 + 3.1\)，`sunbelt_factor`，积灰日损失率（干燥 0.003、潮湿 0.005、沿海 0.008、热带 0.012，封顶 0.25），地形湍流强度表，以及 `capacity_factor_estimate` 的分段表。
- `pv_output` 默认效率 0.18、温度系数 −0.004 /°C。注释写典型晶硅，没有型号规格书。
- 网页 `LOSS_ASSUMPTIONS` 的积灰 2%、交流损耗 1.5% 称为 GB 50797 里常见取值，没有摘到条款号。
- 网页组件档的效率和元/W 单价没有规格书。不改这些单价。
- 等效满发小时 \((\bar v_{100}/10)\times 2000\)，封顶 8760。`runtime/web/src/lib/api/nasa-power.ts` 注释写这是简化模型。
- `pr-analysis.ts` 把运行年限写成 2.5 年，基准性能比从 0.82 起每年减 0.015，系统效率 0.85，提示里写电价 0.4 元/kWh。不改这个电价。
- `tool-executor.ts` 的诊断概率 0.95，铭牌电压电流除以 0.95，以及企业收益乘 0.95。
- `papers/ai.ts` 提示词示例里的电池效率 25.8%。
- `cleaning-decision.ts` 和 `string-analysis.ts` 里的 0.4 元/kWh。不改。
- 对数律粗糙度 0.03 m，风切变默认指数 0.2，折现率默认 8%，清洗间隔在输入无效时返回 30 天。
- 默认风能利用系数 0.45 不是厂商曲线。
- 六省电价表继续不填。国内所得税率仍只看 `FINANCE_CN_TAX_RATE`，空则按 0 并注明，不套用美国税率。
