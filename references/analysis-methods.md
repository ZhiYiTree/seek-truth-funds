# 分析模块代码实现

本文档提供中国基金分析的代码实现（净值、持仓、业绩、ETF、基金经理、分红拆分、规模七大代码模块），可直接复用。SKILL.md 的"十二个分析模块"是能力清单，其中筛选、定投回测、政策、复盘、瓶颈、经理多镜、综合选购分别在各自参考文档中实现。

---

## 模块一：净值分析

### 1.1 基础净值查询

```python
import akshare as ak
import pandas as pd
import numpy as np

def get_nav_history(fund_code, use_cumulative=False):
    """
    获取基金历史净值
    use_cumulative: True 返回累计净值，False 返回单位净值
    基金代码错误或数据源异常时返回空 DataFrame，不抛异常。
    """
    indicator = "累计净值走势" if use_cumulative else "单位净值走势"
    try:
        df = ak.fund_open_fund_info_em(symbol=fund_code, indicator=indicator)
        if df is None or df.empty:
            return pd.DataFrame()
        df["净值日期"] = pd.to_datetime(df["净值日期"])
        df = df.sort_values("净值日期").reset_index(drop=True)
        return df
    except Exception as e:
        print(f"获取基金 {fund_code} 净值失败: {e}")
        return pd.DataFrame()
```

### 1.2 区间收益与回撤分析

```python
def analyze_nav(fund_code, start_date=None, end_date=None):
    """
    净值分析：区间收益、最大回撤、回撤持续期
    """
    df = get_nav_history(fund_code)
    if df is None or df.empty:
        return {"基金代码": fund_code, "error": "无法获取净值数据，请检查基金代码"}
    if start_date:
        df = df[df["净值日期"] >= pd.Timestamp(start_date)]
    if end_date:
        df = df[df["净值日期"] <= pd.Timestamp(end_date)]

    df = df.set_index("净值日期")
    nav_col = "单位净值" if "单位净值" in df.columns else df.columns[1]
    df["日收益率"] = df[nav_col].pct_change()

    # 区间收益
    total_return = (df[nav_col].iloc[-1] / df[nav_col].iloc[0] - 1) * 100

    # 年化收益（数据不足一年时不计算，避免短数据导致年化失真）
    days = (df.index[-1] - df.index[0]).days
    if days >= 365:
        annual_return = ((df[nav_col].iloc[-1] / df[nav_col].iloc[0]) ** (365 / days) - 1) * 100
    else:
        annual_return = None  # 数据不足一年，不计算年化

    # 最大回撤
    df["累计最高"] = df[nav_col].cummax()
    df["回撤"] = (df[nav_col] / df["累计最高"] - 1) * 100
    max_drawdown = df["回撤"].min()

    # 回撤持续期
    drawdown_end = df["回撤"].idxmin()
    # 在回撤最低点之前，找到净值最高的那天作为回撤起始日
    # 注意：不能用 cummax 列的 idxmax（单调递增，最大值必在末尾），要用原始净值列
    drawdown_start = df.loc[:drawdown_end, nav_col].idxmax()
    recovery_mask = (df.index > drawdown_end) & (df[nav_col] >= df.loc[drawdown_start, nav_col])
    if recovery_mask.any():
        recovery_date = df[recovery_mask].index[0]
        recovery_days = (recovery_date - drawdown_end).days
    else:
        recovery_days = None

    return {
        "基金代码": fund_code,
        "区间收益(%)": round(total_return, 2),
        "年化收益(%)": round(annual_return, 2) if annual_return is not None else "数据不足一年",
        "最大回撤(%)": round(max_drawdown, 2),
        "回撤起始日": drawdown_start.date(),
        "回撤最低日": drawdown_end.date(),
        "回撤恢复天数": recovery_days,
        "分析区间": f"{df.index[0].date()} ~ {df.index[-1].date()}",
        "交易天数": len(df),
    }
```

### 1.3 多区间收益快照

```python
def period_returns(fund_code):
    """计算各标准区间收益率。若数据不足以覆盖目标区间则返回 None。"""
    df = get_nav_history(fund_code)
    nav = df.set_index("净值日期")["单位净值"]

    periods = {
        "近1周": pd.Timedelta(weeks=1),
        "近1月": pd.DateOffset(months=1),
        "近3月": pd.DateOffset(months=3),
        "近6月": pd.DateOffset(months=6),
        "近1年": pd.DateOffset(years=1),
        "近2年": pd.DateOffset(years=2),
        "近3年": pd.DateOffset(years=3),
    }

    results = {"基金代码": fund_code}
    latest_date = nav.index[-1]
    earliest_date = nav.index[0]
    for name, offset in periods.items():
        start_date = latest_date - offset
        if earliest_date > start_date:
            results[name] = None
            continue
        mask = nav.index >= start_date
        if mask.sum() > 1:
            r = (nav.iloc[-1] / nav[mask].iloc[0] - 1) * 100
            results[name] = round(r, 2)
        else:
            results[name] = None
    return results
```

---

## 模块二：持仓分析

### 2.1 重仓股透视

```python
def analyze_holdings(fund_code, year=None):
    """分析基金重仓股。year 默认当前年份

    实测 akshare 1.18.64：fund_portfolio_hold_em 返回列名含 '占净值比例'(非'持股比例')、'股票名称'。
    """
    if year is None:
        year = str(pd.Timestamp.now().year)
    df = ak.fund_portfolio_hold_em(symbol=fund_code, date=year)
    if df is None or df.empty:
        return {"基金代码": fund_code, "报告年份": year, "error": "无持仓数据"}, pd.DataFrame()

    # 列名兼容：占净值比例 / 持股比例
    ratio_col = "占净值比例" if "占净值比例" in df.columns else (
        "持股比例" if "持股比例" in df.columns else df.columns[3]
    )
    name_col = "股票名称" if "股票名称" in df.columns else df.columns[2]

    # 重仓股集中度（前十大持仓占比）
    top10_ratio = df[ratio_col].head(10).sum()

    # 持仓变动分析
    holdings_summary = {
        "基金代码": fund_code,
        "报告年份": year,
        "持仓股票数": len(df),
        "前十大集中度(%)": round(top10_ratio, 2),
        "第一大持仓": df.iloc[0][name_col] if len(df) > 0 else None,
        "第一大持仓占比(%)": round(df.iloc[0][ratio_col], 2) if len(df) > 0 else None,
    }
    return holdings_summary, df.head(10)
```

### 2.2 行业分布分析

```python
def analyze_industry_allocation(fund_code, year=None):
    """分析基金行业配置。year 默认当前年份

    实测 akshare 1.18.64：fund_portfolio_industry_allocation_em 返回列名含
    '行业类别'(非'行业')、'占净值比例'(非'比例')。
    """
    if year is None:
        year = str(pd.Timestamp.now().year)
    df = ak.fund_portfolio_industry_allocation_em(symbol=fund_code, date=year)
    if df is None or df.empty:
        return {"基金代码": fund_code, "error": "无行业配置数据"}, pd.DataFrame()

    # 列名兼容
    ind_col = "行业类别" if "行业类别" in df.columns else (
        "行业" if "行业" in df.columns else df.columns[1]
    )
    ratio_col = "占净值比例" if "占净值比例" in df.columns else (
        "比例" if "比例" in df.columns else df.columns[2]
    )

    # 行业集中度（前3大行业占比）
    df = df.sort_values(ratio_col, ascending=False)
    top3_industries = df.head(3)

    return {
        "基金代码": fund_code,
        "行业数量": len(df),
        "前三大行业": top3_industries[ind_col].tolist(),
        "前三大行业占比(%)": round(top3_industries[ratio_col].sum(), 2),
        "第一大行业": top3_industries.iloc[0][ind_col],
        "第一大行业占比(%)": round(top3_industries.iloc[0][ratio_col], 2),
    }, df
```

### 2.3 持仓变动追踪

```python
def track_holdings_change(fund_code, year=None):
    """
    追踪基金买卖变动。year 默认当前年份。
    注意：fund_portfolio_change_em 接口名随 akshare 版本可能变动，此处做安全探测
    """
    if year is None:
        year = str(pd.Timestamp.now().year)
    import logging
    logger = logging.getLogger(__name__)

    # 初始化返回值
    class_summary = None
    merged = None

    # 探测可用的持仓变动接口
    candidate_indicators = ["累计买入", "累计卖出", "持仓明细", "持仓变动"]
    buy_df, sell_df = None, None

    # 尝试 fund_portfolio_change_em
    func = getattr(ak, "fund_portfolio_change_em", None)
    if func is not None:
        for ind in candidate_indicators:
            try:
                df = func(symbol=fund_code, indicator=ind)
                if df is not None and not df.empty:
                    if "买入" in ind:
                        buy_df = df
                    elif "卖出" in ind:
                        sell_df = df
            except Exception as e:
                logger.warning(f"fund_portfolio_change_em(indicator={ind}) 失败: {e}")

    # 如果接口不可用，尝试用 fund_portfolio_hold_em 的多季度对比来推算变动
    if buy_df is None and sell_df is None:
        logger.info("fund_portfolio_change_em 不可用，改用持仓快照对比推算变动")
        try:
            df_current = ak.fund_portfolio_hold_em(symbol=fund_code, date=year)
            df_prev = ak.fund_portfolio_hold_em(symbol=fund_code, date=str(int(year) - 1))
            if df_current is not None and df_prev is not None:
                # 合并对比，找出新增和减少的持仓
                merged = df_current.merge(
                    df_prev[["股票代码", "持股比例"]],
                    on="股票代码", how="outer", suffixes=("_新", "_旧")
                )
                merged["比例变动"] = merged["持股比例_新"].fillna(0) - merged["持股比例_旧"].fillna(0)
                buy_df = merged[merged["比例变动"] > 0].sort_values("比例变动", ascending=False)
                sell_df = merged[merged["比例变动"] < 0].sort_values("比例变动", ascending=True)

                # 五分类标注：参考 fund-manager-tracker 的持仓变动分类
                THRESHOLD = 0.5  # 比例变化阈值（百分点）
                conditions = [
                    (merged["持股比例_旧"].isna() & merged["持股比例_新"].notna()),
                    (merged["比例变动"] >= THRESHOLD),
                    (merged["比例变动"] <= -THRESHOLD),
                    (merged["持股比例_新"].isna() & merged["持股比例_旧"].notna()),
                ]
                merged["变动类型"] = np.select(
                    conditions,
                    ["🆕 新建", "🔺 加仓", "🔻 减仓", "❌ 清仓"],
                    default="➖ 持有"
                )
                class_summary = merged["变动类型"].value_counts().to_dict()
        except Exception as e:
            logger.warning(f"持仓快照对比也失败: {e}")

    if buy_df is None and sell_df is None:
        return {"error": "无法获取持仓变动数据，请检查 akshare 版本"}

    return {
        "买入明细": buy_df,
        "卖出明细": sell_df,
        "变动分类": class_summary,
        "全量变动表": merged,
    }
```

---

## 模块三：业绩评估

### 3.1 完整业绩指标

```python
def full_performance(fund_code, risk_free_rate=0.03):
    """
    计算完整业绩评估指标
    risk_free_rate: 无风险利率（年化），默认3%
    """
    df = get_nav_history(fund_code)
    # 兼容单位净值/累计净值列名，与 analyze_nav 保持一致
    nav_col = "单位净值" if "单位净值" in df.columns else df.columns[1]
    df["日收益率"] = df[nav_col].pct_change()
    daily_returns = df["日收益率"].dropna()

    # 收益指标
    total_return = (df[nav_col].iloc[-1] / df[nav_col].iloc[0] - 1) * 100
    days = (df["净值日期"].iloc[-1] - df["净值日期"].iloc[0]).days
    # 数据不足一年时不计算年化收益，避免短数据导致年化失真
    if days >= 365:
        annual_return = ((df[nav_col].iloc[-1] / df[nav_col].iloc[0]) ** (365 / days) - 1) * 100
    else:
        annual_return = None

    # 风险指标
    annual_vol = daily_returns.std() * np.sqrt(252) * 100
    downside_returns = daily_returns[daily_returns < 0]
    downside_vol = downside_returns.std() * np.sqrt(252) * 100 if len(downside_returns) > 0 else 0

    # 回撤指标
    df["回撤"] = (df[nav_col] / df[nav_col].cummax() - 1) * 100
    max_drawdown = df["回撤"].min()

    # 风险调整收益（年化收益为 None 时不计算）
    if annual_return is not None and annual_vol > 0:
        sharpe = (annual_return / 100 - risk_free_rate) / (annual_vol / 100)
    else:
        sharpe = None

    if annual_return is not None and downside_vol > 0:
        sortino = (annual_return / 100 - risk_free_rate) / (downside_vol / 100)
    else:
        sortino = None

    if annual_return is not None and max_drawdown != 0:
        calmar = (annual_return / 100) / abs(max_drawdown / 100)
    else:
        calmar = None

    return {
        "基金代码": fund_code,
        "总收益(%)": round(total_return, 2),
        "年化收益(%)": round(annual_return, 2) if annual_return is not None else "数据不足一年",
        "年化波动率(%)": round(annual_vol, 2),
        "下行波动率(%)": round(downside_vol, 2),
        "最大回撤(%)": round(max_drawdown, 2),
        "夏普比率": round(sharpe, 3) if sharpe is not None else "N/A",
        "索提诺比率": round(sortino, 3) if sortino is not None else "N/A",
        "卡玛比率": round(calmar, 3) if calmar is not None else "N/A",
        "数据天数": len(df),
    }
```

### 3.2 同类排名查询

```python
def get_peer_rank(fund_code):
    """获取基金同类排名走势"""
    df = ak.fund_open_fund_info_em(symbol=fund_code, indicator="同类排名走势")
    return df
```

---

## 模块四：ETF 专项分析

### 4.1 ETF 实时行情

```python
def get_etf_realtime():
    """获取全部 ETF 实时行情"""
    df = ak.fund_etf_spot_em()
    return df

def get_etf_detail(symbol):
    """获取单只 ETF 实时详情"""
    df = ak.fund_etf_spot_em()
    return df[df["代码"] == symbol]
```

### 4.2 ETF 折溢价分析

```python
def analyze_etf_premium(symbol, days=30):
    """
    ETF 折溢价分析
    折溢价率 = (二级市场收盘价 - 基金净值) / 基金净值 * 100%
    需要将市场价格与当日净值按日期对齐后计算

    数据源选择（已实测 akshare 1.18.64）：
    - 二级市场价格：优先 fund_etf_hist_em(symbol)，东财端不可达时降级 fund_etf_hist_sina(sh/sz+symbol)
    - 基金历史净值：fund_etf_fund_info_em(fund, start_date, end_date)，返回 净值日期/单位净值
      注意：fund_etf_hist_sina 返回的是新浪源二级市场"价格"(date/close)，
      不是基金净值，不能用作折溢价的净值端；fund_etf_fund_daily_em 仅为当日快照无历史。
    """
    # 1. 获取 ETF 二级市场价格：东财优先，新浪降级
    price_df = None
    try:
        price_df = ak.fund_etf_hist_em(symbol=symbol, period="daily", adjust="")
        if price_df is not None and not price_df.empty:
            price_df["日期"] = pd.to_datetime(price_df["日期"])
    except Exception as e:
        print(f"fund_etf_hist_em 获取失败，降级新浪源: {e}")
    if price_df is None or price_df.empty:
        try:
            sina_sym = ("sh" if symbol.startswith("5") else "sz") + symbol
            price_df = ak.fund_etf_hist_sina(symbol=sina_sym)
            price_df = price_df.rename(columns={"date": "日期", "close": "收盘"})
            price_df["日期"] = pd.to_datetime(price_df["日期"])
        except Exception as e:
            return {"error": f"无法获取 ETF {symbol} 的市场价格: {e}"}
    if price_df is None or price_df.empty or "日期" not in price_df.columns:
        return {"error": f"ETF {symbol} 无有效市场价格数据，请检查代码"}
    price_df = price_df.sort_values("日期").tail(days).reset_index(drop=True)

    # 2. 获取 ETF 历史净值（东方财富-场内基金历史净值）
    end_date = price_df["日期"].iloc[-1].strftime("%Y%m%d")
    start_date = price_df["日期"].iloc[0].strftime("%Y%m%d")
    try:
        nav_df = ak.fund_etf_fund_info_em(
            fund=symbol, start_date=start_date, end_date=end_date
        )
    except Exception as e:
        return {"error": f"无法获取 ETF {symbol} 的历史净值: {e}"}
    if nav_df is None or nav_df.empty or "净值日期" not in nav_df.columns:
        return {"error": f"ETF {symbol} 无历史净值数据，请检查代码"}
    nav_df["净值日期"] = pd.to_datetime(nav_df["净值日期"])
    nav_df = nav_df.rename(columns={"净值日期": "日期"})

    # 3. 合并价格与净值，按日期对齐
    merged = price_df[["日期", "收盘"]].merge(
        nav_df[["日期", "单位净值"]], on="日期", how="inner"
    )

    if merged.empty:
        return {"error": "价格与净值日期无法对齐，请检查 ETF 代码或数据源"}

    # 4. 计算折溢价率
    merged["折溢价(%)"] = ((merged["收盘"] - merged["单位净值"]) / merged["单位净值"] * 100).round(4)

    return merged[["日期", "收盘", "单位净值", "折溢价(%)"]]
```

### 4.3 ETF 跟踪误差

```python
def calculate_tracking_error(etf_symbol, index_symbol="000300", days=252):
    """
    计算 ETF 相对基准指数的跟踪误差
    etf_symbol: ETF 代码如 "510300"
    index_symbol: 指数代码如 "000300"（沪深300）

    数据源（已实测 akshare 1.18.64）：
    - ETF 价格：优先 fund_etf_hist_em，东财不可达时降级 fund_etf_hist_sina(sh/sz+symbol)
    - 指数：优先 stock_zh_index_daily_em，东财不可达时降级 stock_zh_index_daily(新浪, sh/sz+symbol)
    新浪源返回列名为 date/close，东财为 日期/收盘，统一归一化。
    """
    # ---- 1. ETF 收益率：东财优先，新浪降级 ----
    etf_df = None
    try:
        etf_df = ak.fund_etf_hist_em(symbol=etf_symbol, period="daily", adjust="qfq")
        etf_df = etf_df.rename(columns={"日期": "date", "收盘": "close"})
    except Exception as e:
        print(f"fund_etf_hist_em 获取失败，降级新浪源: {e}")
    if etf_df is None or etf_df.empty:
        sina_sym = ("sh" if etf_symbol.startswith("5") else "sz") + etf_symbol
        etf_df = ak.fund_etf_hist_sina(symbol=sina_sym)
    etf_df["date"] = pd.to_datetime(etf_df["date"])
    etf_df = etf_df.sort_values("date").tail(days).set_index("date")
    etf_returns = etf_df["close"].pct_change().dropna()

    # ---- 2. 指数收益率：东财优先，新浪降级 ----
    index_prefix = "sz" if index_symbol.startswith("399") else "sh"
    index_df = None
    try:
        index_df = ak.stock_zh_index_daily_em(symbol=f"{index_prefix}{index_symbol}")
        index_df = index_df.rename(columns={"date": "date", "close": "close"})
    except Exception as e:
        print(f"stock_zh_index_daily_em 获取失败，降级新浪源: {e}")
    if index_df is None or index_df.empty:
        index_df = ak.stock_zh_index_daily(symbol=f"{index_prefix}{index_symbol}")
    index_df["date"] = pd.to_datetime(index_df["date"])
    index_df = index_df.sort_values("date").set_index("date")
    index_returns = index_df["close"].pct_change().dropna()

    # 按日期对齐（关键修复：不能直接用 .values 拼接，必须按索引 join）
    aligned = pd.DataFrame({"etf": etf_returns, "index": index_returns}).dropna()

    if len(aligned) == 0:
        return {"error": "ETF 与指数数据日期无法对齐，请检查数据范围"}

    # 跟踪误差
    tracking_error = (aligned["etf"] - aligned["index"]).std() * np.sqrt(252) * 100

    # 跟踪偏离度
    tracking_difference = (aligned["etf"] - aligned["index"]).mean() * 252 * 100

    return {
        "ETF代码": etf_symbol,
        "基准指数": index_symbol,
        "年化跟踪误差(%)": round(tracking_error, 4),
        "年化跟踪偏离度(%)": round(tracking_difference, 4),
    }
```

---

## 模块五：基金经理画像

### 5.1 基金经理信息

```python
def get_fund_manager_info(fund_code):
    """获取基金对应的基金经理信息（已实测 akshare 1.18.64）。

    实测结论：
    - 首选 fund_individual_basic_info_xq：返回 item/value 表，含 '基金经理' 字段，可用。
    - fund_info_ths：部分基金报 '未找到基金信息，网页结构已变化'，不可靠。
    - fund_open_fund_info_em(indicator='基金经理')：返回空 DataFrame，不可用。
    - fund_manager_em：返回全市场经理表，须由调用方按基金代码自行过滤。
    """
    # 首选：雪球源基金基本信息（含基金经理字段）
    try:
        info = ak.fund_individual_basic_info_xq(symbol=fund_code)
        if info is not None and hasattr(info, "shape") and not info.empty:
            return info
    except Exception as e:
        print(f"fund_individual_basic_info_xq 获取失败: {e}")

    # 备选：同花顺源（部分基金会因网页结构变化失败）
    try:
        info_ths = ak.fund_info_ths(symbol=fund_code)
        if info_ths is not None and hasattr(info_ths, "shape") and not info_ths.empty:
            return info_ths
    except Exception as e:
        print(f"fund_info_ths 获取失败: {e}")

    # 最终回退：全市场经理列表（数据量大，调用方需自行按基金代码过滤）
    return ak.fund_manager_em()
```

### 5.2 基金经理任职回报

```python
def analyze_manager_performance(fund_codes):
    """
    分析基金经理管理多只基金的业绩
    """
    results = []
    for code in fund_codes:
        try:
            perf = full_performance(code)
            results.append(perf)
        except Exception as e:
            print(f"{code} 获取失败: {e}")

    return pd.DataFrame(results)
```

### 5.3 基金经理季报观点提取（参考 fund-manager-tracker）

季报中的"管理人展望"原文是判断经理市场看法的重要依据。akshare 无直接公告文本接口，建议通过以下方式获取：

```python
def get_manager_outlook_hint(fund_code, manager_name=None, quarter="最新"):
    """
    生成季报观点搜索指引。akshare 无公告文本接口，
    需借助 WebSearch 或天天基金网公告页面手动获取。
    """
    try:
        info = ak.fund_open_fund_info_em(symbol=fund_code, indicator="基金概况")
        fund_name = info.iloc[0].get("基金简称", fund_code)
        if manager_name is None:
            mgr_info = ak.fund_open_fund_info_em(symbol=fund_code, indicator="基金经理")
            manager_name = mgr_info.iloc[0].get("姓名", "") if mgr_info is not None and not mgr_info.empty else ""
    except Exception:
        fund_name = fund_code

    return {
        "基金": fund_name,
        "经理": manager_name,
        "搜索关键词": f"{fund_name} {manager_name} {quarter} 季报 市场展望",
        "提示": "请用搜索引擎或天天基金网公告页面获取季报原文。"
                 "关注以下段落：管理人报告、市场展望、投资策略和运作分析。",
    }
```

> 五级降级链路（从精准到模糊）：问财公告搜索 → 天天基金公告页 → WebSearch → 基金公司官网 → 持仓间接推断。
> 跨期对比可用关键词打分法：统计积极词汇(看好/乐观/增持等)和谨慎词汇(防御/减持/风险等)的数量变化，标注 ↑更积极 / →基本不变 / ↓转向谨慎。

---

## 模块六：分红与拆分记录

```python
def get_dividend_history(fund_code):
    """获取基金分红送配记录

    实测 akshare 1.18.64：fund_open_fund_info_em(indicator='分红送配详情') 返回空；
    正确接口为 fund_announcement_dividend_em(symbol)，返回基金分红相关公告。
    """
    try:
        df = ak.fund_announcement_dividend_em(symbol=fund_code)
        if df is not None and not df.empty:
            return df
    except Exception as e:
        print(f"fund_announcement_dividend_em 获取失败: {e}")
    return pd.DataFrame()


def get_split_history(fund_code):
    """获取基金拆分记录

    实测 akshare 1.18.64 无独立的 fund_split 接口，fund_open_fund_info_em(indicator='拆分详情')
    返回空。此处从分红公告中按关键词筛选拆分/折算记录作为近似来源；若无则返回空表。
    """
    try:
        df = ak.fund_announcement_dividend_em(symbol=fund_code)
        if df is not None and not df.empty and "公告标题" in df.columns:
            mask = df["公告标题"].astype(str).str.contains("拆分|折算|份额折算", na=False)
            hit = df[mask]
            if not hit.empty:
                return hit.reset_index(drop=True)
    except Exception as e:
        print(f"get_split_history 获取失败: {e}")
    return pd.DataFrame()
```

---

## 模块七：基金规模分析

```python
def analyze_fund_scale(fund_code):
    """分析基金规模变动趋势

    实测 akshare 1.18.64：fund_scale_change_em() 为全市场总量数据，不接受 symbol 参数，
    无法取单只基金规模。单只基金最新规模须从 fund_individual_basic_info_xq 的'最新规模'字段获取。
    """
    # 单只基金最新规模（雪球源）
    latest_scale = None
    try:
        info = ak.fund_individual_basic_info_xq(symbol=fund_code)
        if info is not None and hasattr(info, "shape") and not info.empty:
            row = info[info["item"].astype(str).str.contains("规模", na=False)]
            if not row.empty:
                latest_scale = str(row.iloc[0]["value"])
    except Exception as e:
        print(f"fund_individual_basic_info_xq 获取失败: {e}")

    # 全市场规模变动趋势（参考市场环境，非单只）
    market_scale = None
    try:
        market_scale = ak.fund_scale_change_em()
    except Exception as e:
        print(f"fund_scale_change_em 获取失败: {e}")

    if latest_scale is None and (market_scale is None or market_scale.empty):
        return None

    return {
        "基金代码": fund_code,
        "最新规模": latest_scale,
        "全市场总量参考": market_scale.tail(3) if market_scale is not None else None,
    }
```

---

## 综合分析报告生成

```python
def generate_fund_report(fund_code):
    """
    生成基金综合分析报告
    """
    print(f"{'='*60}")
    print(f"  基金综合分析报告: {fund_code}")
    print(f"{'='*60}\n")

    # 1. 净值分析
    print("【1. 净值分析】")
    try:
        nav_result = analyze_nav(fund_code)
        for k, v in nav_result.items():
            print(f"  {k}: {v}")
    except Exception as e:
        print(f"  获取失败: {e}")

    # 2. 业绩评估
    print("\n【2. 业绩评估】")
    try:
        perf = full_performance(fund_code)
        for k, v in perf.items():
            print(f"  {k}: {v}")
    except Exception as e:
        print(f"  获取失败: {e}")

    # 3. 持仓分析
    print("\n【3. 持仓分析】")
    try:
        summary, top10 = analyze_holdings(fund_code)
        for k, v in summary.items():
            print(f"  {k}: {v}")
        print("\n  前十大重仓股:")
        print(top10[["股票名称", "持股比例"]].to_string(index=False))
    except Exception as e:
        print(f"  获取失败: {e}")

    # 4. 行业分布
    print("\n【4. 行业分布】")
    try:
        ind_summary, ind_df = analyze_industry_allocation(fund_code)
        for k, v in ind_summary.items():
            print(f"  {k}: {v}")
    except Exception as e:
        print(f"  获取失败: {e}")

    # 5. 多区间收益
    print("\n【5. 多区间收益】")
    try:
        periods = period_returns(fund_code)
        for k, v in periods.items():
            print(f"  {k}: {v}%")
    except Exception as e:
        print(f"  获取失败: {e}")

    print(f"\n{'='*60}")
    print("  报告生成完毕")
    print(f"{'='*60}")

# 使用示例
# generate_fund_report("005827")
```
