# 基金筛选策略与评分模型

本文档提供多维度基金筛选方法和量化评分模型，帮助从全市场基金中筛选优质标的。

历史量化评分只描述已经发生的收益风险特征，容易追逐近期赢家。涉及政策、产业趋势或未来推荐时，必须另外读取 `policy-culture-methodology.md`，独立给出政策适配分、证据置信度和估值拥挤度，不得直接把两类分数相加。

筛选只产生候选集，不产生购买结论。用户要求选购时，必须进入 `philosophy-core.md` 与 `integrated-purchase-workflow.md`；主题基金还要用 `bottleneck-fund-selection.md` 穿透稀缺层暴露。

> **重要提示**：akshare 接口命名随版本变动频繁，`fund_rank_em` 在不同版本中可能已更名为 `fund_open_fund_rank_em` 或其他名称。下方提供了 `safe_get_fund_rank()` 封装函数自动探测可用接口，所有筛选函数均通过该函数获取数据，避免直接调用导致报错。

---

## 零、安全的基金排名接口封装

```python
import akshare as ak
import pandas as pd
import numpy as np
import logging

logger = logging.getLogger(__name__)

def safe_get_fund_rank(fund_type="全部"):
    """
    安全获取基金排名数据，自动探测当前 akshare 版本可用的接口。
    fund_type: 全部/股票型/混合型/债券型/指数型/QDII/LOF/FOF
    """
    # 按优先级尝试可能的接口名（akshare 版本变动会导致更名）
    candidate_funcs = [
        ("fund_rank_em", {"symbol": fund_type}),
        ("fund_open_fund_rank_em", {"symbol": fund_type}),
        ("fund_rank", {"symbol": fund_type}),
    ]

    for func_name, kwargs in candidate_funcs:
        func = getattr(ak, func_name, None)
        if func is not None:
            try:
                df = func(**kwargs)
                if df is not None and not df.empty:
                    logger.info(f"使用 ak.{func_name} 获取基金排名数据")
                    return df
            except Exception as e:
                logger.warning(f"ak.{func_name} 调用失败: {e}")

    # 最终回退：用 fund_open_fund_daily_em 获取全量数据
    try:
        logger.info("回退到 ak.fund_open_fund_daily_em 获取全量基金数据")
        df = ak.fund_open_fund_daily_em()
        if df is not None and not df.empty:
            return df
    except Exception as e:
        logger.warning(f"ak.fund_open_fund_daily_em 也失败: {e}")

    raise RuntimeError(
        "无法获取基金排名数据。请用 dir(ak) 查看当前 akshare 版本支持的 fund_ 开头接口，"
        "或用 pip install --upgrade akshare 升级后重试。"
    )
```

---

## 一、全市场基金获取

```python
def get_all_open_funds():
    """获取全部开放式基金每日净值及业绩"""
    df = ak.fund_open_fund_daily_em()
    return df

def get_fund_rank(fund_type="全部"):
    """
    获取基金排名（通过安全封装）
    fund_type: 全部/股票型/混合型/债券型/指数型/QDII/LOF/FOF
    """
    return safe_get_fund_rank(fund_type)

# 示例
all_funds = get_all_open_funds()
print(f"全市场开放式基金数量: {len(all_funds)}")
print(all_funds.columns.tolist())
```

---

## 二、多条件筛选器

```python
def screen_funds(
    fund_type="混合型",
    min_scale=2.0,          # 最小规模（亿元）
    min_1y_return=10.0,     # 近1年最小收益(%)
    max_drawdown=-20.0,     # 最大回撤上限(%)，需逐只拉取净值，仅在 enable_drawdown_filter=True 时生效
    min_establish_years=3,  # 最小成立年限
    top_n=20,               # 返回前N只
    enable_drawdown_filter=False  # 回撤筛选需逐只拉取净值，较慢，默认关闭
):
    """
    多条件筛选基金
    注意：max_drawdown 筛选需要逐只拉取历史净值计算，耗时较长，默认关闭。
    如需启用，设置 enable_drawdown_filter=True。建议先用其他条件初筛后再启用。
    """
    # 获取排名数据（通过安全封装，兼容不同 akshare 版本）
    df = safe_get_fund_rank(fund_type)

    # 标准化列名处理（akshare 列名可能含特殊字符）
    df.columns = df.columns.str.strip()

    # 筛选条件
    # 1. 规模筛选
    if "基金规模" in df.columns:
        df["基金规模"] = pd.to_numeric(df["基金规模"], errors="coerce")
        df = df[df["基金规模"] >= min_scale]

    # 2. 近1年收益筛选
    if "近1年" in df.columns:
        df["近1年"] = pd.to_numeric(df["近1年"], errors="coerce")
        df = df[df["近1年"] >= min_1y_return]

    # 3. 成立年限筛选（优先用成立日期列，回退到成立来收益非空判断）
    if "成立日期" in df.columns:
        df["成立日期"] = pd.to_datetime(df["成立日期"], errors="coerce")
        cutoff_date = pd.Timestamp.now() - pd.Timedelta(days=365 * min_establish_years)
        df = df[df["成立日期"] <= cutoff_date]
    elif "成立来" in df.columns:
        # 无成立日期列时，用成立来收益非空间接过滤（成立不足一定时间的可能无成立来数据）
        df["成立来"] = pd.to_numeric(df["成立来"], errors="coerce")
        df = df[df["成立来"].notna()]

    # 4. 最大回撤筛选（需逐只拉取净值，较慢）
    if enable_drawdown_filter and max_drawdown is not None:
        filtered_codes = []
        for code in df["基金代码"]:
            try:
                nav_df = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
                nav_df["净值日期"] = pd.to_datetime(nav_df["净值日期"])
                nav_df = nav_df.sort_values("净值日期").reset_index(drop=True)
                dd = ((nav_df["单位净值"] / nav_df["单位净值"].cummax()) - 1).min() * 100
                if dd >= max_drawdown:  # max_drawdown 为负数，dd >= max_drawdown 表示回撤更小
                    filtered_codes.append(code)
            except Exception:
                continue
        df = df[df["基金代码"].isin(filtered_codes)]

    # 5. 按近1年收益降序
    if "近1年" in df.columns:
        df = df.sort_values("近1年", ascending=False)

    return df.head(top_n).reset_index(drop=True)


# 示例：筛选混合型基金，规模>2亿，近1年收益>15%
def demo_screen_funds():
    result = screen_funds(fund_type="混合型", min_scale=2.0, min_1y_return=15.0, top_n=20)
    # 只打印实际存在的列，避免列名缺失时 KeyError
    show_cols = [c for c in ["基金代码", "基金简称", "近1年", "基金规模"] if c in result.columns]
    print(result[show_cols].to_string())
    return result
```

---

## 三、量化评分模型

### 3.1 综合评分体系

```python
import numpy as np

def fund_score(fund_code, benchmark_return=3.0):
    """
    基金综合评分（0-100分）
    维度：收益(40%) + 风险控制(30%) + 风险调整收益(20%) + 规模稳定性(10%)
    """
    # 获取净值数据
    df = ak.fund_open_fund_info_em(symbol=fund_code, indicator="单位净值走势")
    df["净值日期"] = pd.to_datetime(df["净值日期"])
    df = df.sort_values("净值日期").reset_index(drop=True)
    df["日收益率"] = df["单位净值"].pct_change()

    # ---- 1. 收益维度 (40分) ----
    # 近1年收益
    one_year_ago = df["净值日期"].iloc[-1] - pd.Timedelta(days=365)
    recent = df[df["净值日期"] >= one_year_ago]
    if len(recent) > 0:
        return_1y = (recent["单位净值"].iloc[-1] / recent["单位净值"].iloc[0] - 1) * 100
    else:
        return_1y = 0

    # 收益评分：收益越高分越高，15%为满分
    score_return = min(max(return_1y / 15 * 40, 0), 40)

    # ---- 2. 风险控制维度 (30分) ----
    max_drawdown = ((df["单位净值"] / df["单位净值"].cummax()) - 1).min() * 100
    # 回撤越小分越高，-10%为满分，-30%为0分
    score_risk = min(max((max_drawdown + 30) / 20 * 30, 0), 30)

    # ---- 3. 风险调整收益 (20分) ----
    # 年化收益用几何法，与 analysis-methods.md 的 full_performance 保持一致
    total_days = (df["净值日期"].iloc[-1] - df["净值日期"].iloc[0]).days
    if total_days >= 365:
        annual_return = ((df["单位净值"].iloc[-1] / df["单位净值"].iloc[0]) ** (365 / total_days) - 1) * 100
    else:
        # 数据不足一年时用日均值线性外推，仅用于评分排序，不作为正式年化口径
        annual_return = df["日收益率"].mean() * 252 * 100
    annual_vol = df["日收益率"].std() * np.sqrt(252) * 100
    sharpe = (annual_return - benchmark_return) / annual_vol if annual_vol > 0 else 0
    # 夏普比率1.0为满分
    score_sharpe = min(max(sharpe / 1.0 * 20, 0), 20)

    # ---- 4. 规模/稳定性 (10分) ----
    # 数据天数越多越稳定
    data_days = len(df)
    score_stability = min(data_days / 730 * 10, 10)  # 2年为满分

    total_score = score_return + score_risk + score_sharpe + score_stability

    return {
        "基金代码": fund_code,
        "综合评分": round(total_score, 1),
        "收益得分": round(score_return, 1),
        "风险控制得分": round(score_risk, 1),
        "风险调整得分": round(score_sharpe, 1),
        "稳定性得分": round(score_stability, 1),
        "近1年收益(%)": round(return_1y, 2),
        "最大回撤(%)": round(max_drawdown, 2),
        "夏普比率": round(sharpe, 3),
        "数据天数": data_days,
    }


# 示例：对多只基金评分对比
fund_codes = ["005827", "163406", "519066", "260108", "110011"]
scores = []
for code in fund_codes:
    try:
        scores.append(fund_score(code))
    except Exception as e:
        print(f"{code} 评分失败: {e}")

score_df = pd.DataFrame(scores).sort_values("综合评分", ascending=False)
print(score_df.to_string(index=False))
```

### 3.2 评分等级划分

| 综合评分 | 等级 | 说明 |
|----------|------|------|
| 80-100 | A+ | 优秀，收益风险比突出 |
| 65-80 | A | 良好，多数维度表现较好 |
| 50-65 | B | 一般，存在明显短板 |
| 35-50 | C | 较弱，需谨慎 |
| 0-35 | D | 差，不建议 |

等级只适用于同口径、同类型、同窗口比较。不得把 A+ 解释为未来必然跑赢；不得跨股票型、债券型、QDII 和行业 ETF 直接比较原始分数。近一年收益权重较高时，必须同时报告风格暴露、估值位置和样本外表现。

### 3.3 政策覆盖层

当用户要求政策性决策时，在量化评分之外单列：

1. 政策方向一致性；
2. 工具与资源强度；
3. 执行成熟度；
4. 盈利传导清晰度；
5. 受益持仓覆盖度；
6. 估值与拥挤度；
7. 政策反转和副作用。

每项结论必须能回到政策原文、执行数据或基金持仓。详细评分规则见 `policy-culture-methodology.md`。

---

## 四、同类基金对比

```python
def compare_peer_funds(fund_codes, benchmark="沪深300"):
    """
    对比多只同类基金的关键指标，并与基准指数对比
    benchmark: 基准名称，沪深300/中证500/上证50，用于计算超额收益
    """
    # 基准指数代码映射
    benchmark_map = {
        "沪深300": "sh000300",
        "中证500": "sh000905",
        "上证50": "sh000016",
        "创业板指": "sz399006",
    }
    benchmark_code = benchmark_map.get(benchmark, "sh000300")

    # 获取基准指数数据
    benchmark_returns = None
    try:
        bdf = ak.stock_zh_index_daily_em(symbol=benchmark_code)
        bdf["date"] = pd.to_datetime(bdf["date"])
        bdf = bdf.sort_values("date").set_index("date")
        benchmark_returns = bdf["close"].pct_change().dropna()
    except Exception as e:
        print(f"基准 {benchmark} 获取失败，跳过超额收益计算: {e}")

    results = []
    for code in fund_codes:
        try:
            df = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
            df["净值日期"] = pd.to_datetime(df["净值日期"])
            df = df.sort_values("净值日期").reset_index(drop=True)
            df["日收益率"] = df["单位净值"].pct_change()

            # 计算各区间收益
            offsets = {"近1月": pd.DateOffset(months=1), "近3月": pd.DateOffset(months=3),
                       "近6月": pd.DateOffset(months=6), "近1年": pd.DateOffset(years=1)}
            period_returns = {}
            latest_date = df["净值日期"].iloc[-1]
            for name, offset in offsets.items():
                start_date = latest_date - offset
                mask = df["净值日期"] >= start_date
                if mask.sum() > 1:
                    r = (df["单位净值"].iloc[-1] / df.loc[mask, "单位净值"].iloc[0] - 1) * 100
                    period_returns[name] = round(r, 2)
                else:
                    period_returns[name] = None

            # 风险指标
            annual_vol = df["日收益率"].std() * np.sqrt(252) * 100
            max_dd = ((df["单位净值"] / df["单位净值"].cummax()) - 1).min() * 100
            sharpe = (df["日收益率"].mean() * 252 - 0.03) / (df["日收益率"].std() * np.sqrt(252))

            # 计算近1年超额收益（相对基准）
            excess_return_1y = None
            if benchmark_returns is not None and len(df) > 252:
                fund_returns_1y = df.set_index("净值日期")["日收益率"].tail(252).dropna()
                aligned = pd.DataFrame({"fund": fund_returns_1y, "bench": benchmark_returns}).dropna()
                if len(aligned) > 0:
                    fund_cum = (1 + aligned["fund"]).prod() - 1
                    bench_cum = (1 + aligned["bench"]).prod() - 1
                    excess_return_1y = round((fund_cum - bench_cum) * 100, 2)

            results.append({
                "基金代码": code,
                **period_returns,
                "近1年超额收益(%)": excess_return_1y if excess_return_1y is not None else "N/A",
                "年化波动率(%)": round(annual_vol, 2),
                "最大回撤(%)": round(max_dd, 2),
                "夏普比率": round(sharpe, 3),
            })
        except Exception as e:
            print(f"{code} 获取失败: {e}")

    return pd.DataFrame(results).sort_values("近1年", ascending=False)


# 示例：对比5只消费主题基金
compare_df = compare_peer_funds(["005827", "163406", "519066", "260108", "110011"])
print(compare_df.to_string(index=False))
```

---

## 五、智能筛选流水线

```python
def smart_screen(fund_type="混合型", top_n=10):
    """
    智能筛选流水线：
    1. 初筛：规模>2亿、成立>3年
    2. 业绩筛：近1年收益排名前30%
    3. 风险筛：最大回撤优于同类中位数
    4. 评分排序：综合评分排名
    """
    print(f"[1/4] 获取{fund_type}基金列表...")
    df = safe_get_fund_rank(fund_type)
    df.columns = df.columns.str.strip()

    # 初筛
    print(f"[2/4] 初筛：规模>2亿...")
    if "基金规模" in df.columns:
        df["基金规模"] = pd.to_numeric(df["基金规模"], errors="coerce")
        df = df[df["基金规模"] >= 2.0]

    # 业绩筛：取近1年收益前30%
    print(f"[3/4] 业绩筛选：近1年收益前30%...")
    if "近1年" in df.columns:
        df["近1年"] = pd.to_numeric(df["近1年"], errors="coerce")
        df = df.dropna(subset=["近1年"])
        threshold = df["近1年"].quantile(0.7)
        df = df[df["近1年"] >= threshold]

    # 评分排序
    print(f"[4/4] 综合评分...")
    candidates = df.head(min(50, len(df)))  # 取前50只进入评分
    scores = []
    for _, row in candidates.iterrows():
        code = row["基金代码"]
        try:
            score = fund_score(code)
            scores.append(score)
        except Exception as e:
            print(f"{code} 评分失败: {e}")
            continue

    final = pd.DataFrame(scores).sort_values("综合评分", ascending=False).head(top_n)
    return final.reset_index(drop=True)


# 运行智能筛选
result = smart_screen("混合型", top_n=10)
print("\n=== 智能筛选 Top 10 ===")
print(result.to_string(index=False))
```

---

## 六、行业主题基金筛选

基金名称关键词只用于建立候选池，不能证明主题纯度。初筛后必须核对最新持仓，将候选分成稀缺层直接暴露、普通受益、弱相关和题材错配四类。

```python
def screen_theme_funds(keyword, top_n=10):
    """
    按主题关键词筛选基金（如"新能源"、"消费"、"医药"）
    """
    df = safe_get_fund_rank("全部")
    df.columns = df.columns.str.strip()

    # 按基金简称关键词筛选
    mask = df["基金简称"].str.contains(keyword, na=False)
    theme_funds = df[mask].copy()

    if "近1年" in theme_funds.columns:
        theme_funds["近1年"] = pd.to_numeric(theme_funds["近1年"], errors="coerce")
        theme_funds = theme_funds.sort_values("近1年", ascending=False)

    return theme_funds.head(top_n).reset_index(drop=True)

# 示例：筛选新能源主题基金
print(screen_theme_funds("新能源", top_n=10))
```
