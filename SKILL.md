---
name: seek-truth-funds
description: Comprehensive analysis, comparison, screening, purchase evaluation, portfolio construction, and review of Chinese and global mutual funds and ETFs. Use for NAV, holdings, performance, manager quality, policy exposure, macro/liquidity effects, industry bottlenecks, ETF market structure, DCA/backtests, user-fit decisions, or forecast calibration involving A-share, Hong Kong, US, QDII, ETF, LOF, FOF, bond, commodity, money-market, or open-end funds.
---

# 实事求基：综合基金分析与选购

> 本 Skill 提供研究与决策支持，不执行交易，不承诺收益。历史表现不代表未来。

## 产品原则

1. 用户目标与风险约束先于基金排名。
2. 事实、推断、情景和行动含义分开。
3. 以毛泽东思想的实事求是、调查研究、矛盾分析和实践闭环统领所有专项框架；用邓小平的发展与改革检验、陈云的求实与综合平衡校正行动。
4. 当前市场、政策、法律、产品状态必须实时核验并标明日期。
5. 数据不足时降级结论，不填补、不猜测。
6. 文化、文学、名人和技术流派只提供问题镜头，不提供免检答案。
7. 《国富论》《资本论》解释生产与价值，史学和治理经典解释制度与人，艾丽解释金融管道，缠论只约束场内执行，豆豆作品用于文化激励检查；不得将任何来源独立包装成预测圣杯。统一主线见 `classic-works-methodology.md`。

## 方法层级

发生冲突时按此顺序处理：

1. 用户期限、流动性、最大回撤和现有组合；
2. 基金身份、合同、净值、持仓、费用和可核验事实；
3. `philosophy-core.md` 的实践—认识循环与矛盾分析；
4. `classic-works-methodology.md` 的生产—制度—金融—价格统一框架；
5. 政策、宏观、产业瓶颈、经理质量、文化激励和市场结构镜头；
6. 量化评分、回测和技术指标；
7. 条件式选购结论。

不得用多人投票、名人权威、漂亮叙事或单一指标覆盖上层约束。

## 请求路由

| 用户意图 | 加载文件 | 输出 |
|---|---|---|
| 经典著作视角、综合政经分析、方法论总览 | `philosophy-core.md` + `classic-works-methodology.md` | 统一传导诊断 |
| 净值、收益、回撤、波动 | `analysis-methods.md` | 事实报告 |
| 持仓、行业、风格、重叠 | `analysis-methods.md` | 持仓穿透 |
| 筛选、排名、候选池 | `fund-screening.md` | 候选集，不直接推荐 |
| ETF 折溢价、跟踪误差 | `analysis-methods.md` | ETF 专项 |
| 定投、组合、回测 | `backtest-guide.md` | 含成本与基准的回测 |
| 基金经理能力与风格 | `manager-thinking-lenses.md` + `culture-incentive-lens.md` | 经理质量六问 |
| 政策影响、政策受益 | `policy-culture-methodology.md` | 政策六阶传导 |
| 宏观、流动性、美元、黄金、债券 | `no-nonsense-macro-lens.md` | 资产负债表与规则链 |
| 产业链、卡位、主题基金 | `bottleneck-fund-selection.md` | 层级与稀缺暴露排序 |
| ETF 时机、趋势、结构 | `market-structure-execution-lens.md` | 条件响应，不作必然预测 |
| 选购、推荐、哪只适合、配置 | `integrated-purchase-workflow.md` + `philosophy-core.md` | 决策卡与选购等级 |
| 复盘、上次判断、准确率 | `reflection-loop.md` | 校准和错误归因 |
| 数据失败、接口变化 | `data-sources.md` + `troubleshooting.md` | 降级或阻断说明 |

只加载当前任务需要的参考文件。不要一次性读取全部方法论。

## 通用工作流

### 1. 定义对象

确认基金代码、份额、市场、币种、类别和基准。同名或多份额无法唯一定位时先澄清。

### 2. 定义用户约束

选购或配置请求必须获得：

- 资金期限；
- 流动性需求；
- 最大可承受回撤；
- 已有资产或主要重叠；
- 目标：保值、现金流、长期增值、阶段配置或高弹性。

缺失且会改变结论时，停止选购评级；仍可提供事实分析。

### 3. 获取并核验数据

按 `data-sources.md` 的统一封装和降级链获取数据。至少记录：

- 数据源和获取时间；
- 净值区间；
- 持仓报告期及披露滞后；
- 基准和无风险利率口径；
- 缺失值、代理值和默认值。

基金披露持仓不得冒充实时持仓。当前政策与行情必须联网核验。

### 4. 抓主要矛盾

加载 `philosophy-core.md`；综合决策同时加载 `classic-works-methodology.md`。只选 1—2 个当前主导项，写明：

- 主要矛盾及主要方面；
- 内因与外因；
- 量变指标与转换阈值；
- 正面证据、反面证据和未知项；
- 实践检验窗口。

随后执行发展结果与改革阶段检验、财政—信用—供给—外汇综合平衡，再沿“生产与价值 → 制度与激励 → 金融与分配 → 基金持仓 → 价格与执行”闭合传导链。禁止把经典著作拆成互不相干的观点投票。

### 5. 选择专项镜头

最多选择 2—3 个与对象最相关的镜头，并加入一个反向镜头挑战结论：

- 政策六阶；
- 宏观流动性与硬约束；
- Serenity 产业瓶颈；
- 基金经理多镜；
- 技术—制度—文化与反救世主；
- ETF 递归市场结构。

专项镜头必须回到持仓、财务、净值或用户约束。

### 6. 量化与比较

在同类别、同窗口、同基准下比较：

- 收益、超额收益、波动、最大回撤、下行风险；
- 夏普、卡玛、信息比率、跟踪误差；
- 费用、规模、流动性、折溢价；
- 持仓集中、风格暴露、换手、经理任期；
- 与现有组合的相关性和重叠。

筛选分只生成候选，不等于未来收益预测。

### 7. 情景与选购

涉及决策时给 Bull/Base/Bear 三情景，概率合计 100%，每个情景包含条件、收益区间和失效条件。

使用 `integrated-purchase-workflow.md` 产生以下等级之一：

- 优先研究；
- 条件适配；
- 观察等待；
- 不适配；
- 数据不足。

不得使用“必涨、稳赚、抄底、重仓梭哈”等确定性语言。

### 8. 机械审核与留痕

综合选购必须通过：

```powershell
python scripts/decision_gate.py decision.json
```

存在 critical 时停止方向性输出。涉及推荐、配置、跑赢/跑输或政策预测时，用 `reflection_log.py record` 留下概率、期限和失效条件。

## 四道硬门

任一失败即不得输出“优先研究”或配置区间：

1. **对象门**：代码、份额、类别、币种或基准不明确。
2. **数据门**：关键数据过期、来源不明、持仓期未知或指标不可比。
3. **逻辑门**：主要矛盾、传导链、反证或失效条件缺失。
4. **适配门**：用户期限、流动性或回撤边界未知。

## 专项边界

### 宏观与艾丽式结构分析

使用 `no-nonsense-macro-lens.md` 的“现象—资产负债表—流动性—抵押品/规则—硬约束—基金传导”。表达可以直接，但不得把节目观点当实时事实或复制个人身份。

### 缠论启发的市场结构

只作为交易所基金执行层。坚持级别匹配、结构分类、收盘确认和条件响应。背离仅作预警；规则未经样本外和成本测试不得用于选购结论。

### 豆豆作品的制度文化启发

只用于技术—制度—文化、客观条件和反救世主检查。小说情节与人物对白不是实证材料，不得证明政策、市场或经理事实。

## 数据与代码规则

- 优先调用 `data-sources.md` 中的容错封装，不直接依赖单一接口。
- 计算前按日期升序、去重并说明缺失处理。
- 场外基金长期收益优先累计净值或含分红口径。
- 场内 ETF 回测使用复权价格，并计入费用、滑点和折溢价。
- 年化指标不足一年时标注不可用，不强行年化。
- 回测禁止前视偏差、幸存者偏差和事后挑参数。
- 依赖版本与运行说明见 `README.md` 和 `requirements.txt`。

## 复盘与自我进步

运行：

```powershell
python scripts/reflection_log.py summary
python scripts/reflection_log.py rules
```

只有至少三个已关闭、跨基金或跨时点案例支持时，才可晋升经验规则。失败记录不可删除；经验规则不得自动改写本 Skill、放宽硬门或提高用户风险偏好。

## 输出契约

事实查询保持简短；综合选购按下列顺序：

```text
结论等级与适合谁
用户目标与组合角色
主要矛盾、主要方面及转换阈值
生产—制度—金融—持仓—净值传导（按需展开政策 / 宏观 / 产业）
持仓穿透与经理质量
量化底盘与同类比较
估值、拥挤度和赔率
Bull / Base / Bear
最强反证、未知项和失效条件
替代基金与机会成本
观察指标、复核日期和记录 ID
数据来源、截止日和持仓报告期
```

所有报告结尾保留一句简洁风险边界，不重复长篇免责声明。

## 资源索引

- 数据与代码：`data-sources.md`、`analysis-methods.md`、`fund-screening.md`、`backtest-guide.md`
- 路由与故障：`routing-guide.md`、`troubleshooting.md`
- 统一金融方法论：`classic-works-methodology.md`（毛泽东思想为骨架）
- 哲学与政策：`philosophy-core.md`、`policy-culture-methodology.md`
- 宏观结构：`no-nonsense-macro-lens.md`
- 产业瓶颈：`bottleneck-fund-selection.md`
- 经理与文化：`manager-thinking-lenses.md`、`culture-incentive-lens.md`
- 市场执行：`market-structure-execution-lens.md`
- 综合选购：`integrated-purchase-workflow.md`
- 复盘学习：`reflection-loop.md`

## 发布验证

发布前运行：

```powershell
python scripts/release_check.py
python scripts/release_check.py --online
```

离线检查必须全绿；在线检查受第三方数据源状态影响，失败时区分产品缺陷与外部服务故障。
