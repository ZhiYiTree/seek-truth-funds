# 模块路由指南

本文档将用户的自然语言意图映射到具体的分析模块和参考文档，帮助快速定位正确的代码实现。

---

## 一、意图到模块的映射表

| 用户意图关键词 | 对应模块 | 参考文档 | 核心函数 |
|----------------|----------|----------|----------|
| 净值、涨跌、收益、回撤 | 模块1: 净值分析 | analysis-methods.md §1 | `analyze_nav()`, `period_returns()` |
| 持仓、重仓股、行业、换手 | 模块2: 持仓分析 | analysis-methods.md §2 | `analyze_holdings()`, `analyze_industry_allocation()` |
| 业绩、排名、夏普、波动率 | 模块3: 业绩评估 | analysis-methods.md §3 | `full_performance()`, `get_peer_rank()` |
| 筛选、找基金、推荐、排名 | 模块4: 基金筛选 | fund-screening.md | `screen_funds()`, `fund_score()`, `smart_screen()` |
| 定投、定期投资、微笑曲线 | 模块5: 定投模拟 | backtest-guide.md §1 | `simulate_dca()`, `smile_curve_analysis()` |
| ETF、折溢价、跟踪误差 | 模块6: ETF 专项 | analysis-methods.md §4 | `analyze_etf_premium()`, `calculate_tracking_error()` |
| 基金经理、谁管的、任职 | 模块7: 基金经理 | analysis-methods.md §5 | `get_fund_manager_info()`, `analyze_manager_performance()` |
| 组合、配置、多只基金 | 组合回测 | backtest-guide.md §2 | `backtest_portfolio()`, `optimize_portfolio()` |
| 综合、全面分析、报告 | 综合报告 | analysis-methods.md 综合分析报告章节 | `generate_fund_report()` |
| 政策、规划、会议、监管、受益方向 | 经世政策分析 | policy-culture-methodology.md | 政策证据卡、六阶传导、政策适配分 |
| 复盘、上次判断、预测准确、改进 | 反思与校准 | reflection-loop.md | `reflection_log.py close/summary/rules` |
| 产业链、瓶颈、稀缺层、主题基金纯度 | 产业瓶颈研究 | bottleneck-fund-selection.md | 层级排序、持仓暴露、证据阶梯 |
| 基金经理风格、能力、容量、长期持有 | 经理多镜 | manager-thinking-lenses.md | 经理质量六问、相关镜头 |
| 选购、推荐、哪只更适合、配置 | 综合选购 | philosophy-core.md + integrated-purchase-workflow.md | `decision_gate.py` |

---

## 二、典型场景路由

### 场景1: "帮我看看 005827 这只基金怎么样"

**路由**: 综合分析 → `generate_fund_report("005827")`

该函数会依次执行净值分析、业绩评估、持仓分析、行业分布、多区间收益，输出完整报告。

### 场景1b: "张坤加仓了什么？减仓了什么？"

**路由**: 持仓变动追踪 → `track_holdings_change(fund_code)`

五分类变动明细：🆕新建 / 🔺加仓 / ➖持有 / 🔻减仓 / ❌清仓。若 akshare 支持 fund_portfolio_change_em 则直接用买卖记录，否则用相邻季度的持仓快照差分推算。

### 场景1c: "张坤最新的季报观点是什么？"

**路由**: 基金经理 → `get_manager_outlook_hint(fund_code)`

生成搜索指引（基金名+经理名+季报关键词），引导通过 WebSearch 或天天基金公告页获取原文。

### 场景2: "我想定投易方达蓝筹精选，每月1000，收益怎么样"

**路由**: 定投模拟 → `simulate_dca("005827", start_date, end_date, 1000)`

需要确认用户想看哪个时间段的定投。如未指定，默认用近 2 年数据。

### 场景3: "帮我找几只好的混合型基金"

**路由**: 基金筛选 → `smart_screen("混合型", top_n=10)`

智能筛选流水线：初筛（规模>2亿）→ 业绩筛（前30%）→ 综合评分排序。

### 场景4: "510300 这只 ETF 折溢价多少"

**路由**: ETF 专项 → `analyze_etf_premium("510300", days=30)`

计算最近 30 天的折溢价率。如需更多天数，调整 `days` 参数。

### 场景5: "对比这几只消费基金 005827、163406、519066"

**路由**: 同类对比 → `compare_peer_funds(["005827", "163406", "519066"], benchmark="沪深300")`

计算各区间收益、风险指标，并与沪深300基准对比计算超额收益。

### 场景6: "005827 的基金经理是谁，管了多久"

**路由**: 基金经理画像 → `get_fund_manager_info("005827")`

获取基金经理信息，再用 `analyze_manager_performance()` 分析其管理基金的业绩。

### 场景7: "我想配一个基金组合，005827 占 40%，163406 占 30%，519066 占 30%"

**路由**: 组合回测 → `backtest_portfolio({"005827": 0.4, "163406": 0.3, "519066": 0.3}, start_date, end_date)`

需要确认回测区间和调仓频率（默认月度调仓）。

### 场景8: "这只基金最近一年回撤多少，什么时候开始回撤的"

**路由**: 净值分析 → `analyze_nav("005827")`

返回区间收益、最大回撤、回撤起始日、回撤最低日、回撤恢复天数。

### 场景9: "SPY 最近一年的收益和回撤怎么样"

**路由**: 跨市场分析 → 先用 `get_fund_data("SPY", market="US")` 获取数据，再计算指标

美股 ETF 通过 yfinance 获取，列名与中国基金不同（Close 而非单位净值），需适配后计算。

```python
def demo_us_etf_analysis():
    """美股 ETF 跨市场分析示例。get_fund_data 定义在 data-sources.md 第七节，
    使用前需将其复制到本地 data_sources.py 或直接内联。"""
    try:
        from data_sources import get_fund_data
    except ImportError:
        raise ImportError("请先将 data-sources.md 第七节的 get_fund_data 复制到 data_sources.py")
    df, source = get_fund_data("SPY", start_date="2023-01-01", market="US")
    # yfinance 返回列名：Open, High, Low, Close, Volume
    # 统一为净值格式后用 analyze_nav 逻辑计算
    return df, source
```

### 场景10: "盈富基金 02800 和沪深300 ETF 510300 哪个表现好"

**路由**: 跨市场对比 → 分别获取港股和 A 股 ETF 数据，统一计算收益率后对比

```python
def demo_cross_market_compare():
    """A/H 股 ETF 跨市场对比示例。get_fund_data 见 data-sources.md 第七节。"""
    try:
        from data_sources import get_fund_data
    except ImportError:
        raise ImportError("请先将 data-sources.md 第七节的 get_fund_data 复制到 data_sources.py")
    hk_df, _ = get_fund_data("02800", start_date="2023-01-01", market="HK")
    cn_df, _ = get_fund_data("510300", start_date="2023-01-01", market="CN")
    # 分别计算收益、回撤后对比
    return hk_df, cn_df
```

### 场景11: "我想定投标普500 ETF"

**路由**: 定投模拟 → 用 yfinance 获取 SPY 数据后执行 `simulate_dca` 逻辑

注意美股 ETF 无"单位净值"概念，用收盘价代替。

### 场景12: "这次产业政策利好哪些基金"

**路由**: 经世政策分析 → 读取 `policy-culture-methodology.md`

先核验政策原文、日期和发布层级，再判断其处于方向、工具、资源、执行、经营还是净值阶段。用实际持仓而非基金名称建立传导链，最后叠加量化底盘、估值和拥挤度分析。

### 场景13: "复盘你上次对这只基金的判断"

**路由**: 反思与校准 → 读取 `reflection-loop.md`

先用 `reflection_log.py summary` 查看账本，再按分析 ID 关闭到期记录。区分方向、幅度、时点、政策阶段、持仓漂移和估值错误；不得根据结果倒推当时不存在的理由。

### 场景14: "AI 算力主题基金里哪只更值得研究"

**路由**: 产业瓶颈研究 → `bottleneck-fund-selection.md`

先把需求变化拆到产业层级，判断稀缺环节与替代路径，再穿透候选基金持仓。不能从近期涨幅榜或基金名称开始。

### 场景15: "比较两只主动基金，哪只适合长期买"

**路由**: 综合选购 → `philosophy-core.md` + `manager-thinking-lenses.md` + `integrated-purchase-workflow.md`

先确认用户期限和最大回撤，再比较经理稳定能力、规模容量、持仓质量、估值、费用及组合重叠。填决策卡并通过 `decision_gate.py` 后才能给选购等级。

---

## 三、模糊意图处理

当用户意图不明确时，按以下优先级处理：

1. **提及具体基金代码** → 默认执行综合分析 `generate_fund_report()`
2. **提及"定投"关键词** → 执行定投模拟
3. **仅提及"筛选/找"且没有购买决策** → 执行基金筛选
4. **提及"推荐/选购/买/配置/哪只适合"** → 执行综合选购
5. **提及"对比/比较"** → 先同类对比；若涉及选择则升级为综合选购
6. **提及产业链、瓶颈、卡位或主题纯度** → 执行产业瓶颈研究
7. **提及基金经理风格、能力或容量** → 执行经理多镜
8. **提及政策、会议、规划或监管** → 执行经世政策分析并叠加量化底盘
9. **提及复盘、上次、准确率或改进** → 执行反思与校准
10. **其他模糊请求** → 询问用户具体想了解什么

---

## 四、基金代码查询

用户可能提供基金名称而非代码。通过以下方式查询：

```python
import akshare as ak

def find_fund_code(keyword):
    """通过关键词搜索基金代码"""
    df = ak.fund_open_fund_daily_em()
    mask = df["基金简称"].str.contains(keyword, na=False)
    matches = df[mask][["基金代码", "基金简称"]]
    if len(matches) == 0:
        print(f"未找到包含 '{keyword}' 的基金")
        return None
    elif len(matches) == 1:
        return matches.iloc[0]["基金代码"]
    else:
        print(f"找到 {len(matches)} 只匹配基金:")
        print(matches.head(10).to_string(index=False))
        print("\n请确认具体基金代码")
        return matches
```
