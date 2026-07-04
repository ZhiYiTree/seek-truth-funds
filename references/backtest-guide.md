# 定投与组合回测指南

本文档提供基金定投模拟、组合回测的完整实现，以及与 backtrader 的集成方案。

---

## 一、定投模拟

### 1.1 基础定投模拟

```python
import akshare as ak
import pandas as pd
import numpy as np

def simulate_dca(fund_code, start_date, end_date, amount=1000, freq="M"):
    """
    基础定投模拟
    fund_code: 基金代码
    start_date / end_date: 定投区间
    amount: 每次定投金额
    freq: 定投频率 M=月, W=周, D=日
    """
    df = ak.fund_open_fund_info_em(symbol=fund_code, indicator="单位净值走势")
    df["净值日期"] = pd.to_datetime(df["净值日期"])
    mask = (df["净值日期"] >= start_date) & (df["净值日期"] <= end_date)
    df = df[mask].sort_values("净值日期").reset_index(drop=True)

    # 按频率取定投日（每月/周/日第一个交易日）
    if freq == "M":
        df["周期"] = df["净值日期"].dt.to_period("M")
    elif freq == "W":
        df["周期"] = df["净值日期"].dt.to_period("W")
    else:
        df["周期"] = df["净值日期"]

    dca_dates = df.groupby("周期").first()

    total_invested = 0
    total_shares = 0
    records = []

    for date, row in dca_dates.iterrows():
        shares = amount / row["单位净值"]
        total_shares += shares
        total_invested += amount
        records.append({
            "定投日": row["净值日期"],
            "净值": row["单位净值"],
            "买入份额": round(shares, 4),
            "累计份额": round(total_shares, 4),
            "累计投入": total_invested,
            "当日市值": round(total_shares * row["单位净值"], 2),
        })

    final_nav = df["单位净值"].iloc[-1]
    final_value = total_shares * final_nav
    profit = final_value - total_invested

    # 年化收益（数据不足一年时不计算，避免短数据导致年化失真）
    total_days = (df["净值日期"].iloc[-1] - df["净值日期"].iloc[0]).days
    if total_days >= 365:
        annualized = round(((final_value / total_invested) ** (365 / total_days) - 1) * 100, 2)
    else:
        annualized = "数据不足一年"

    summary = {
        "基金代码": fund_code,
        "定投频率": freq,
        "定投期数": len(dca_dates),
        "每期金额": amount,
        "累计投入": total_invested,
        "期末市值": round(final_value, 2),
        "累计收益": round(profit, 2),
        "收益率(%)": round((profit / total_invested) * 100, 2),
        "年化收益率(%)": annualized,
    }

    return summary, pd.DataFrame(records)
```

### 1.2 微笑曲线分析

```python
def smile_curve_analysis(fund_code, start_date, end_date, amount=1000):
    """
    定投微笑曲线分析：展示定投过程中成本与净值的关系

    参数:
        fund_code: 基金代码
        start_date: 开始日期
        end_date: 结束日期
        amount: 每次定投金额，默认1000

    返回:
        DataFrame: 包含日期、净值、平均成本、成本偏离(%)的数据
    """
    df = ak.fund_open_fund_info_em(symbol=fund_code, indicator="单位净值走势")
    df["净值日期"] = pd.to_datetime(df["净值日期"])
    mask = (df["净值日期"] >= start_date) & (df["净值日期"] <= end_date)
    df = df[mask].sort_values("净值日期").reset_index(drop=True)

    # 月度定投
    df["月份"] = df["净值日期"].dt.to_period("M")
    dca_dates = df.groupby("月份").first()

    total_shares = 0
    total_invested = 0
    avg_costs = []

    for _, row in dca_dates.iterrows():
        shares = amount / row["单位净值"]
        total_shares += shares
        total_invested += amount
        avg_cost = total_invested / total_shares
        avg_costs.append({
            "日期": row["净值日期"],
            "净值": row["单位净值"],
            "平均成本": round(avg_cost, 4),
            "成本偏离(%)": round((row["单位净值"] / avg_cost - 1) * 100, 2),
        })

    cost_df = pd.DataFrame(avg_costs)
    return cost_df
```

### 1.3 不同频率对比

```python
def compare_dca_freq(fund_code, start_date, end_date, amount_monthly=4000):
    """
    对比不同定投频率的收益
    月定投4000 = 周定投1000 = 日定投200
    """
    freqs = {
        "月定投": ("M", amount_monthly),
        "周定投": ("W", amount_monthly / 4),
        "日定投": ("D", amount_monthly / 20),
    }

    results = []
    for name, (freq, amt) in freqs.items():
        summary, _ = simulate_dca(fund_code, start_date, end_date, amount=amt, freq=freq)
        summary["策略"] = name
        results.append(summary)

    return pd.DataFrame(results)
```

### 1.4 止盈策略回测

```python
def dca_with_stop_profit(fund_code, start_date, end_date, amount=1000, target_return=0.20):
    """
    带止盈的定投策略：
    - 每月定投
    - 累计收益率达到目标后全部赎回
    - 赎回后重新开始定投
    """
    df = ak.fund_open_fund_info_em(symbol=fund_code, indicator="单位净值走势")
    df["净值日期"] = pd.to_datetime(df["净值日期"])
    mask = (df["净值日期"] >= start_date) & (df["净值日期"] <= end_date)
    df = df[mask].sort_values("净值日期").reset_index(drop=True)

    total_invested = 0           # 当前轮次投入（止盈后清零）
    total_shares = 0             # 当前轮次份额（止盈后清零）
    total_profit = 0             # 累计已止盈收益
    grand_total_invested = 0     # 历史累计总投入（不清零，用于最终统计）
    rounds = 0

    df["月份"] = df["净值日期"].dt.to_period("M")
    dca_dates = df.groupby("月份").first()

    for date, row in dca_dates.iterrows():
        # 定投
        shares = amount / row["单位净值"]
        total_shares += shares
        total_invested += amount
        grand_total_invested += amount

        # 检查止盈
        current_value = total_shares * row["单位净值"]
        current_return = (current_value / total_invested - 1) if total_invested > 0 else 0

        if current_return >= target_return and total_shares > 0:
            profit = current_value - total_invested
            total_profit += profit
            total_shares = 0
            total_invested = 0
            rounds += 1

    # 期末清算未止盈的持仓
    final_nav = df["单位净值"].iloc[-1]
    if total_shares > 0:
        final_value = total_shares * final_nav
        total_profit += (final_value - total_invested)

    return {
        "基金代码": fund_code,
        "止盈目标(%)": target_return * 100,
        "止盈轮数": rounds,
        "累计总投入(元)": round(grand_total_invested, 2),
        "总收益(元)": round(total_profit, 2),
        "总收益率(%)": round((total_profit / grand_total_invested) * 100, 2) if grand_total_invested > 0 else 0,
    }
```

---

## 二、组合回测

### 2.1 基金组合回测

```python
def backtest_portfolio(fund_weights, start_date, end_date, rebalance_freq="M"):
    """
    基金组合回测（支持定期调仓）
    fund_weights: {"005827": 0.4, "163406": 0.3, "519066": 0.3}
    rebalance_freq: 调仓频率 M=月, Q=季, Y=年, None=不调仓（买入持有）
    """
    # 获取所有基金净值
    nav_data = {}
    for code in fund_weights:
        df = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
        df["净值日期"] = pd.to_datetime(df["净值日期"])
        df = df[(df["净值日期"] >= start_date) & (df["净值日期"] <= end_date)]
        df = df.sort_values("净值日期").set_index("净值日期")
        nav_data[code] = df["单位净值"]

    # 合并为一个 DataFrame
    nav_df = pd.DataFrame(nav_data).dropna()
    returns_df = nav_df.pct_change().dropna()

    weights = pd.Series(fund_weights)

    if rebalance_freq is None:
        # 买入持有：不调仓，权重随净值漂移
        # 用净值直接归一化计算，避免 (1+pct_change).cumprod() 的浮点累积误差
        # （实测长序列 cumprod 与净值比误差可达 1%，影响 total_return 正确性）
        nav_normalized = nav_df / nav_df.iloc[0]  # 各基金归一化净值
        portfolio_nav = (nav_normalized * weights).sum(axis=1)
        portfolio_returns = portfolio_nav.pct_change()
    else:
        # 定期调仓：每个周期首个交易日恢复到目标权重
        if rebalance_freq == "M":
            periods = nav_df.index.to_period("M")
        elif rebalance_freq == "Q":
            periods = nav_df.index.to_period("Q")
        elif rebalance_freq == "Y":
            periods = nav_df.index.to_period("Y")
        else:
            periods = nav_df.index.to_period("M")

        # 找出每个周期的首个交易日（调仓日）
        rebalance_dates = nav_df.groupby(periods).apply(lambda x: x.index[0])
        is_rebalance = pd.Series(False, index=nav_df.index)
        is_rebalance.loc[rebalance_dates] = True

        # 逐日计算组合收益，调仓日重置权重
        portfolio_returns = pd.Series(index=returns_df.index, dtype=float)
        current_weights = weights.copy()

        for date in returns_df.index:
            daily_return = (returns_df.loc[date] * current_weights).sum()
            portfolio_returns.loc[date] = daily_return

            # 更新权重（随净值漂移）
            new_values = (1 + returns_df.loc[date]) * current_weights
            current_weights = new_values / new_values.sum()

            # 调仓日：恢复到目标权重（直接用布尔值判断，O(1)）
            if is_rebalance.loc[date]:
                current_weights = weights.copy()

        # 组合净值曲线（调仓模式用累计收益反算净值）
        portfolio_nav = (1 + portfolio_returns).cumprod()

    # 统一：去掉第一行 NaN
    portfolio_returns = portfolio_returns.dropna()

    # 归一化净值曲线到 1.0 起点，修正 cumprod 首行为 (1+r) 带来的基准偏差
    portfolio_nav = portfolio_nav / portfolio_nav.iloc[0]

    # 业绩指标
    total_return = (portfolio_nav.iloc[-1] - 1) * 100
    days = (portfolio_nav.index[-1] - portfolio_nav.index[0]).days
    if days >= 365:
        # 年化用日历天数 365/days，与 analysis-methods.md 的 analyze_nav 保持一致
        annual_return = (portfolio_nav.iloc[-1] ** (365 / days) - 1) * 100
    else:
        annual_return = None
    annual_vol = portfolio_returns.std() * np.sqrt(252) * 100
    max_drawdown = ((portfolio_nav / portfolio_nav.cummax()) - 1).min() * 100

    if annual_return is not None and annual_vol > 0:
        sharpe = (annual_return / 100 - 0.03) / (annual_vol / 100)
    else:
        sharpe = None

    return {
        "组合基金": list(fund_weights.keys()),
        "权重": fund_weights,
        "调仓频率": rebalance_freq if rebalance_freq else "买入持有",
        "总收益(%)": round(total_return, 2),
        "年化收益(%)": round(annual_return, 2) if annual_return is not None else "数据不足一年",
        "年化波动率(%)": round(annual_vol, 2),
        "最大回撤(%)": round(max_drawdown, 2),
        "夏普比率": round(sharpe, 3) if sharpe is not None else "N/A",
        "回测天数": len(portfolio_nav),
    }
```

### 2.2 组合优化（最小方差）

```python
def optimize_portfolio(fund_codes, start_date, end_date):
    """
    最小方差组合优化
    """
    from scipy.optimize import minimize

    # 获取数据
    nav_data = {}
    for code in fund_codes:
        df = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
        df["净值日期"] = pd.to_datetime(df["净值日期"])
        df = df[(df["净值日期"] >= start_date) & (df["净值日期"] <= end_date)]
        nav_data[code] = df.set_index("净值日期")["单位净值"]

    nav_df = pd.DataFrame(nav_data).dropna()
    returns_df = nav_df.pct_change().dropna()

    # 协方差矩阵
    cov_matrix = returns_df.cov() * 252

    n = len(fund_codes)

    # 目标函数：最小化组合方差
    def portfolio_variance(weights):
        return np.dot(weights, np.dot(cov_matrix, weights))

    # 约束：权重之和=1
    constraints = {"type": "eq", "fun": lambda w: np.sum(w) - 1}
    # 边界：0 <= w <= 1
    bounds = tuple((0, 1) for _ in range(n))
    # 初始权重
    init_weights = np.array([1 / n] * n)

    result = minimize(portfolio_variance, init_weights, method="SLSQP",
                      constraints=constraints, bounds=bounds)

    optimal_weights = result.x

    return dict(zip(fund_codes, [round(w, 4) for w in optimal_weights]))
```

---

## 三、backtrader 集成

### 3.1 将基金数据导入 backtrader

```python
import akshare as ak
import pandas as pd

# backtrader 为可选重型依赖，缺失时以下类/函数仍可加载，调用时给出清晰错误。
try:
    import backtrader as bt
    _BT_AVAILABLE = True
except ImportError:
    bt = None
    _BT_AVAILABLE = False


def _require_backtrader():
    """统一在调用入口检查 backtrader 是否可用，避免定义期失败。"""
    if not _BT_AVAILABLE:
        raise ImportError(
            "本功能需要可选依赖 backtrader，请执行: pip install backtrader"
        )


# backtrader 缺失时用 object 作占位基类，保证类定义不报错；调用时由 _require_backtrader 拦截
_DataBase = bt.feeds.PandasData if _BT_AVAILABLE else object
_StratBase = bt.Strategy if _BT_AVAILABLE else object


class FundData(_DataBase):
    """自定义基金数据 Feed，将基金净值映射为 OHLCV"""
    params = (
        ("datetime", None),       # 用 DataFrame 的索引作为日期
        ("open", "open"),         # 指定列名，让 backtrader 读取 DataFrame 中对应的列
        ("high", "high"),
        ("low", "low"),
        ("close", "close"),
        ("volume", "volume"),
        ("openinterest", -1),     # 基金无持仓量概念，设为 -1 表示不存在
    )


def load_fund_to_bt(fund_code, start_date, end_date):
    """将基金净值数据加载为 backtrader 格式"""
    _require_backtrader()
    df = ak.fund_open_fund_info_em(symbol=fund_code, indicator="单位净值走势")
    df["净值日期"] = pd.to_datetime(df["净值日期"])
    mask = (df["净值日期"] >= start_date) & (df["净值日期"] <= end_date)
    df = df[mask].sort_values("净值日期").set_index("净值日期")

    # backtrader 需要 OHLCV 格式，基金用净值作为 close
    bt_df = pd.DataFrame({
        "open": df["单位净值"],
        "high": df["单位净值"],
        "low": df["单位净值"],
        "close": df["单位净值"],
        "volume": 0,
    }, index=df.index)

    return FundData(dataname=bt_df)
```

### 3.2 定投策略（backtrader 实现）

```python
class DCAStrategy(_StratBase):
    """定投策略"""
    params = (
        ("amount", 1000),       # 每次定投金额
        ("freq_days", 22),      # 定投间隔（交易日）
    )

    def __init__(self):
        self.day_count = 0
        self.total_invested = 0

    def next(self):
        self.day_count += 1
        if self.day_count % self.params.freq_days == 0:
            price = self.data.close[0]
            size = self.params.amount / price
            self.buy(size=size)
            self.total_invested += self.params.amount


def run_dca_backtest(fund_code, start_date, end_date, amount=1000):
    """运行定投回测"""
    _require_backtrader()
    cerebro = bt.Cerebro()
    data = load_fund_to_bt(fund_code, start_date, end_date)
    cerebro.adddata(data)
    cerebro.addstrategy(DCAStrategy, amount=amount)
    cerebro.broker.setcash(1000000)  # 充足资金
    cerebro.broker.setcommission(commission=0.001)  # 0.1% 手续费

    print(f"初始资金: {cerebro.broker.getvalue():.2f}")
    results = cerebro.run()
    final_value = cerebro.broker.getvalue()
    print(f"期末资金: {final_value:.2f}")

    strategy = results[0]
    print(f"累计投入: {strategy.total_invested:.2f}")
    print(f"收益: {final_value - 1000000 - strategy.total_invested:.2f}")

    return cerebro
```

### 3.3 均线定投增强策略

```python
class MAEnhancedDCA(_StratBase):
    """均线增强定投：低于均线多投，高于均线少投"""
    params = (
        ("ma_period", 60),        # 60日均线
        ("base_amount", 1000),    # 基础定投金额
        ("freq_days", 22),        # 月度定投
    )

    def __init__(self):
        self.ma = bt.indicators.SimpleMovingAverage(self.data.close, period=self.params.ma_period)
        self.day_count = 0
        self.total_invested = 0

    def next(self):
        self.day_count += 1
        if self.day_count % self.params.freq_days == 0:
            price = self.data.close[0]
            ma_value = self.ma[0]

            # 低于均线：加倍定投；高于均线：半额定投
            if price < ma_value:
                amount = self.params.base_amount * 2
            else:
                amount = self.params.base_amount * 0.5

            size = amount / price
            self.buy(size=size)
            self.total_invested += amount
```

---

## 四、回测结果可视化

```python
import matplotlib.pyplot as plt
import matplotlib
# 解决中文显示问题
matplotlib.rcParams['font.sans-serif'] = ['SimHei', 'Microsoft YaHei', 'Noto Sans CJK SC']
matplotlib.rcParams['axes.unicode_minus'] = False

def plot_dca_result(fund_code, start_date, end_date, amount=1000):
    """可视化定投结果"""
    summary, records = simulate_dca(fund_code, start_date, end_date, amount)

    fig, axes = plt.subplots(2, 1, figsize=(12, 8))

    # 上图：净值 vs 平均成本
    ax1 = axes[0]
    ax1.plot(records["定投日"], records["净值"], label="基金净值", color="blue")
    ax1.plot(records["定投日"], records["净值"].rolling(3).mean(), label="净值均线", color="lightblue")
    ax1.set_title(f"{fund_code} 定投微笑曲线")
    ax1.set_ylabel("净值/成本")
    ax1.legend()
    ax1.grid(True, alpha=0.3)

    # 下图：累计投入 vs 市值
    ax2 = axes[1]
    ax2.plot(records["定投日"], records["累计投入"], label="累计投入", color="gray", linestyle="--")
    ax2.plot(records["定投日"], records["当日市值"], label="持仓市值", color="red")
    ax2.fill_between(records["定投日"], records["累计投入"], records["当日市值"],
                     where=records["当日市值"] >= records["累计投入"],
                     alpha=0.3, color="green", label="盈利")
    ax2.fill_between(records["定投日"], records["累计投入"], records["当日市值"],
                     where=records["当日市值"] < records["累计投入"],
                     alpha=0.3, color="red", label="亏损")
    ax2.set_title("定投收益曲线")
    ax2.set_ylabel("金额（元）")
    ax2.legend()
    ax2.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig("dca_result.png", dpi=150, bbox_inches="tight")
    plt.show()

    print(f"\n定投总结:")
    for k, v in summary.items():
        print(f"  {k}: {v}")
```
