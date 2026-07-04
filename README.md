# 实事求基（seek-truth-funds）

> 从事实出发，向风险负责，让每个基金结论都能被验证。

> ⚠️ **免责声明**：本 Skill 仅提供数据分析工具，不构成任何投资建议。基金历史业绩不代表未来表现。

面向中国及全球公募基金/ETF 的综合分析、选购决策与复盘 Skill。以毛泽东思想中的实践认识论、调查研究和矛盾分析为操作骨架，以邓小平的发展改革检验和陈云的综合平衡校正行动，用经典政治经济学解释生产与价值、史学与治理经典解释制度与人、现代财经与市场结构解释金融管道和执行，最终回到用户适配与可证伪复盘。

## 特性

- **中国基金**：场外基金、场内 ETF、LOF、QDII（数据源：akshare、efinance、baostock）
- **美股基金/ETF**：SPY、QQQ、IVV 等（数据源：yfinance、akshare）
- **港股基金/ETF**：盈富基金 02800、恒生中国企业 ETF 02828 等（数据源：yfinance、akshare）
- 所有数据源均无需申请 Token 即可使用
- 决策卡 + 量化门槛校验（`scripts/decision_gate.py`）
- 反思日志 + Brier 自校准闭环（`scripts/reflection_log.py`）
- 离线产品契约 + 可选在线数据源发布检查（`scripts/release_check.py`）
- 艾丽式宏观结构、递归市场结构、技术—制度—文化与反救世主镜头

## 安装

### 环境要求

- Python 3.10+
- 网络可访问东方财富 / 新浪财经（akshare 数据源）

### 步骤

```bash
git clone <your-repo-url> seek-truth-funds
cd seek-truth-funds

# 安装核心依赖（必需）
pip install -r requirements.txt

# 若需定投/组合回测的完整 backtrader 引擎，安装可选依赖
pip install backtrader
```

> 可选依赖（efinance / baostock / yfinance / backtrader）缺失不会阻断 Skill 加载，仅对应降级功能不可用，调用时会给出清晰的 `pip install` 提示。

## 快速上手

### 1. 查询基金净值

```python
import akshare as ak
df = ak.fund_open_fund_info_em(symbol="005827", indicator="单位净值走势")
print(df.tail())
```

### 2. 综合分析一只基金

参考 `references/analysis-methods.md` 中的 `analyze_nav()`、`full_performance()` 等函数：

```python
# 净值分析：区间收益、最大回撤、回撤恢复天数
summary = analyze_nav("005827")
print(summary)
```

### 3. 筛选混合型基金

参考 `references/fund-screening.md` 中的 `smart_screen()`：

```python
result = smart_screen(fund_type="混合型", top_n=10)
print(result[["基金代码", "综合评分", "近1年收益(%)", "夏普比率"]])
```

### 4. ETF 折溢价分析

参考 `references/analysis-methods.md` 中的 `analyze_etf_premium()`（含东财→新浪双源降级）：

```python
df = analyze_etf_premium("510300", days=30)
print(df.tail())
```

### 5. 选购决策校验

填写决策卡 JSON 后用 `decision_gate.py` 校验必填项、三场景概率和、置信度门槛：

```bash
python scripts/decision_gate.py path/to/decision_card.json
python scripts/decision_gate.py --template > decision_card.json  # 生成模板
```

## 运行测试

先运行不依赖网络或第三方金融接口的产品契约测试：

```bash
python scripts/release_check.py
```

发布前再运行在线数据源检查；该步骤会直接从 `references/*.md` 提取代码块，并真实调用 akshare：

```bash
python scripts/release_check.py --online
```

预期输出（已实测 akshare 1.18.64 / pandas 2.3.3）：

```
共提取 47 个代码块，加载失败 0 个
待测函数 29 个：可用 29，缺失 0
PASS: 29  FAIL: 0  SKIP: 0
```

> 在线测试受第三方接口、网络和交易日状态影响。失败时应区分代码缺陷、接口变更和外部服务故障；不得修改测试去迎合当前输出。

## 目录结构

```
seek-truth-funds/
├── SKILL.md                          # Skill 入口与能力清单
├── requirements.txt                  # 依赖声明（核心 + 可选）
├── LICENSE                           # MIT
├── README.md                         # 本文件
├── .gitignore
├── references/                       # 方法论与代码实现
│   ├── data-sources.md               # 数据源与统一封装（含降级链）
│   ├── analysis-methods.md           # 净值/持仓/业绩/ETF/经理等分析函数
│   ├── fund-screening.md             # 基金筛选与评分
│   ├── backtest-guide.md             # 定投与组合回测
│   ├── routing-guide.md              # 意图到模块路由
│   ├── classic-works-methodology.md  # 毛泽东思想统领的统一金融方法论
│   ├── philosophy-core.md            # 实践论/矛盾论研究内核
│   ├── integrated-purchase-workflow.md  # 选购决策流程
│   ├── bottleneck-fund-selection.md  # 产业瓶颈选基
│   ├── manager-thinking-lenses.md    # 基金经理多镜分析
│   ├── policy-culture-methodology.md # 政策传导六阶段
│   ├── no-nonsense-macro-lens.md     # 资产负债表/流动性/抵押品/硬约束
│   ├── market-structure-execution-lens.md # ETF 多级别结构与条件执行
│   ├── culture-incentive-lens.md     # 技术/制度/文化与反救世主检查
│   ├── reflection-loop.md            # 反思与校准
│   └── troubleshooting.md            # 常见问题
├── scripts/                          # 可执行工具
│   ├── decision_gate.py              # 决策卡校验
│   ├── reflection_log.py             # 反思日志管理
│   └── release_check.py              # 发布候选检查入口
├── tests/
│   ├── test_product_contracts.py      # 离线产品契约
│   ├── test_all_functions.py         # 在线端到端冒烟
│   └── test_layers.py                # 数值/边界/降级分层测试
└── agents/
    └── openai.yaml                   # Agent 配置
```

## 数据源降级链

为提升网络鲁棒性，核心函数已实现多源降级：

| 场景 | 主源 | 降级源 |
|---|---|---|
| 基金净值 | akshare 东方财富 | efinance |
| ETF 历史价格 | akshare 东方财富 | akshare 新浪 (`fund_etf_hist_sina`) |
| ETF 历史净值 | `fund_etf_fund_info_em` | — |
| 指数行情 | `stock_zh_index_daily_em` | `stock_zh_index_daily`（新浪） |
| 美股 ETF | yfinance | akshare 新浪 |
| 港股 ETF | yfinance | akshare 新浪 |

## 版本

- 当前版本：1.0.0-rc3
- akshare 实测版本：1.18.64
- 最后更新：2026-07-04

## 经典著作与方法来源

本 Skill 不再把来源并列成投票镜头，而是形成“具体条件—调查—主要矛盾—发展与平衡校正—生产与价值—制度与激励—金融与分配—基金映射—估值执行—实践复核”的单一主线。毛泽东思想负责方法架构，邓小平和陈云补足现实治理与风险校正，其他著作按解释层次嵌入。详见 [`references/classic-works-methodology.md`](references/classic-works-methodology.md)。

| # | 著作 | 作者 | 核心贡献 | 在基金分析中的落点 |
|---|------|------|---------|-------------------|
| 架构 | 毛泽东思想 | 实事求是、调查研究、矛盾分析、战略战术、实践闭环 | 决定整个研究程序与纠错方式 |
| 行动校正 | 《邓小平文选》 | 发展结果、工具务实、试点扩围、改革与稳定 | 检验政策和产业变化是否真正有效 |
| 风险校正 | 《陈云文选》 | 只唯实、交换比较反复、综合平衡、量力而行 | 约束财政、信用、供给、外汇和仓位规模 |
| 生产与价值 | 《国富论》《资本论》 | 分工、市场范围、竞争、价值实现、资本循环与分配 | 判断增长质量、利润归属和周期脆弱性 |
| 制度与行为 | 《史记》《资治通鉴》《贞观政要》、豆豆作品 | 利益、人事、治理、兼听、守成、文化与激励 | 判断执行能力、代理风险和组织韧性 |
| 金融与执行 | 艾丽财经、缠中说禅 | 资产负债表、流动性、硬约束、多级别条件响应 | 连接宏观到基金，并约束场内执行 |

### 使用边界

- 所有经典著作提供**分析框架和问题意识**，不是免检结论。
- 任何推论必须回到当前可验证数据和用户具体约束。
- 经典名句不得替代数据、替代逻辑、替代对反证的认真考虑。
- 当不同来源结论冲突时，以数据为准、以主要矛盾为纲、以风险为底线。

## 许可证

[MIT](LICENSE)
