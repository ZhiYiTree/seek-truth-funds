# 数据源接口完整清单与容错策略

本文档汇总全市场基金数据源接口，覆盖中国基金、美股 ETF、港股 ETF，并提供容错降级策略。

## 全市场数据源概览

| 市场 | 主力数据源 | 备选数据源 | 代码格式 |
|------|-----------|-----------|----------|
| 中国基金 | akshare | efinance / baostock | 6位数字（如 005827） |
| 美股 ETF | yfinance | akshare `stock_us_daily` | 字母代码（如 SPY） |
| 港股 ETF | yfinance | akshare `stock_hk_daily` | 数字（yf用2800.HK，ak用02800） |

---

## 一、akshare 基金接口清单

akshare 是本 Skill 的主力数据源，基金接口以 `fund_` 开头，数据来源为东方财富/天天基金。

### 1.1 开放式基金净值

| 接口 | 功能 | 关键参数 | 返回字段示例 |
|------|------|----------|--------------|
| `fund_open_fund_info_em(symbol, indicator)` | 单只基金净值/业绩/概况 | `indicator`: 单位净值走势/累计净值走势/累计收益率走势/同类排名走势/分红送配详情/拆分详情/基金概况/基金经理（后两项随版本可能返回字典或 DataFrame，使用前用 `__doc__` 核实） | 净值日期、单位净值、日增长率 |
| `fund_open_fund_daily_em()` | 全部开放基金每日净值 | 无 | 基金代码、基金简称、单位净值、累计净值、日增长率、近1周/近1月/近3月/近6月/近1年/近2年/近3年/今年来/成立来 |
| `fund_etf_fund_daily_em()` | ETF 每日净值 | 无 | 基金代码、基金简称、单位净值、累计净值 |
| `fund_etf_hist_sina(symbol)` | ETF 历史净值（新浪源） | `symbol`: 如 sz159919 | date、净值 |

### 1.2 基金持仓

| 接口 | 功能 | 关键参数 |
|------|------|----------|
| `fund_portfolio_hold_em(symbol, date)` | 基金重仓股持仓 | `date`: 年份如 "2024" |
| `fund_portfolio_industry_allocation_em(symbol, date)` | 基金行业配置 | `date`: 年份 |
| `fund_portfolio_bond_hold_em(symbol, date)` | 基金债券持仓 | `date`: 年份 |
| `fund_portfolio_change_em(symbol, indicator)` | 基金持仓变动 | `indicator`: 累计买入/累计卖出 |
| `fund_portfolio_hold_detail_em(symbol)` | 基金持仓明细 | — |

### 1.3 基金评级与规模

| 接口 | 功能 | 关键参数 |
|------|------|----------|
| `fund_rating_sh()` | 上海证券基金评级 | — |
| `fund_rating_zs()` | 招商证券基金评级 | — |
| `fund_rating_ja()` | 济安金信基金评级 | — |
| `fund_scale_change_em(symbol)` | 基金规模变动 | `symbol`: 基金代码 |
| `fund_scale_open_sina(symbol)` | 基金规模（新浪源） | — |

### 1.4 基金经理

| 接口 | 功能 | 关键参数 |
|------|------|----------|
| `fund_manager_em()` | 基金经理列表 | — |
| `fund_individual_basic_info_xq(symbol)` | 基金基本信息（雪球源） | `symbol`: 基金代码 |

### 1.5 ETF 专项

| 接口 | 功能 | 关键参数 |
|------|------|----------|
| `fund_etf_spot_em()` | ETF 实时行情 | — |
| `fund_etf_hist_em(symbol, period, adjust)` | ETF 历史行情（K线） | `period`: daily/weekly/monthly; `adjust`: qfq/hfq/"" |
| `fund_etf_category_sina(symbol)` | ETF 分类（新浪） | `symbol`: 分类代码 |
| `fund_etf_fund_info_em()` | ETF 基金信息 | — |

### 1.6 LOF 与 QDII

| 接口 | 功能 |
|------|------|
| `fund_lof_spot_em()` | LOF 实时行情 |
| `fund_lof_hist_em(symbol, period, adjust)` | LOF 历史行情 |
| `fund_qdii_hist_em(symbol)` | QDII 历史净值 |
| `fund_qdii_daily_em()` | QDII 每日净值 |

### 1.7 基金筛选与排行

| 接口 | 功能 | 关键参数 |
|------|------|----------|
| `fund_purchase_em()` | 可申购基金列表 | — |
| `fund_rank_em(symbol)` | 基金排名（接口名可能随版本变动，筛选请用 fund-screening.md 中的 `safe_get_fund_rank`） | `symbol`: 全部/股票型/混合型/债券型/指数型/QDII/LOF/FOF |

---

## 二、efinance 基金接口清单

efinance 基于东方财富，接口更简洁，适合作为 akshare 的备选。

### 2.1 基金净值

```python
def demo_efinance_fund():
    """efinance 基金净值/基本信息示例（需 pip install efinance）。"""
    import efinance as ef
    # 基金净值数据
    fund_data = ef.fund.get_quote_history(fund_code='005827')
    # 返回字段：基金代码、日期、单位净值、累计净值、涨跌幅
    # 基金基本信息
    fund_info = ef.fund.get_base_info(fund_code='005827')
    return fund_data, fund_info
```

### 2.2 基金持仓

```python
# efinance 的持仓接口名称随版本变化较大，建议先查看可用方法：
# import efinance as ef
# print(dir(ef.fund))  # 查看当前版本支持的方法

# 方式一（如果当前版本支持）：
# holdings = ef.fund.get_port_info(fund_code='005827')

# 方式二（推荐）：直接用 akshare 获取持仓，efinance 仅作为净值备选
# holdings = ak.fund_portfolio_hold_em(symbol='005827', date='2024')
```

> **注意**：efinance 核心稳定接口为 `get_quote_history`（净值）和 `get_base_info`（基本信息）。持仓接口名称在不同版本中变化频繁，获取持仓建议优先使用 akshare 的 `fund_portfolio_hold_em`。使用前务必用 `dir(ef.fund)` 查看当前版本实际可用方法。

---

## 三、baostock 基金/场内接口

baostock 适合获取场内 ETF/LOF 的历史 K 线数据。

```python
def demo_baostock_etf():
    """baostock 场内 ETF 历史 K 线示例（需 pip install baostock）。"""
    import baostock as bs
    # 登录
    lg = bs.login()
    # 获取场内基金（ETF/LOF）历史 K 线
    rs = bs.query_history_k_data_plus(
        "sh.510300",  # 沪深300ETF
        "date,code,open,high,low,close,volume,amount",
        start_date="2023-01-01",
        end_date="2024-12-31",
        frequency="d",
        adjustflag="2"  # 1:后复权 2:前复权 3:不复权
    )
    # 登出
    bs.logout()
    return rs
```

### baostock 场内基金代码规则

| 市场 | 代码前缀 | 示例 |
|------|----------|------|
| 上海 | sh.5 | sh.510300（沪深300ETF） |
| 深圳 | sz.15 | sz.159919（嘉实300） |
| 深圳 | sz.16 | sz.161725（招商白酒LOF） |

---

## 四、容错降级策略

### 4.1 数据源自动降级封装

```python
import akshare as ak
import pandas as pd
import logging

# efinance/baostock/yfinance 为可选降级数据源，缺失时不应阻断加载，
# 仅在实际调用降级路径时才 import（lazy import），避免主模块强依赖。
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def get_fund_nav(fund_code, indicator="单位净值走势"):
    """
    获取基金净值，自动降级：
    akshare -> efinance -> 报错
    """
    # 第一优先级：akshare
    try:
        df = ak.fund_open_fund_info_em(symbol=fund_code, indicator=indicator)
        if df is not None and not df.empty:
            logger.info(f"akshare 成功获取 {fund_code} 净值数据")
            return df, "akshare"
    except Exception as e:
        logger.warning(f"akshare 获取失败: {e}")

    # 降级：efinance（lazy import，未安装则跳过）
    try:
        import efinance as ef
        df = ef.fund.get_quote_history(fund_code=fund_code)
        if df is not None and not df.empty:
            logger.info(f"efinance 降级获取 {fund_code} 净值数据")
            return df, "efinance"
    except Exception as e:
        logger.warning(f"efinance 获取失败: {e}")

    raise RuntimeError(f"所有数据源均无法获取基金 {fund_code} 的净值数据")


def get_fund_holdings(fund_code, year="2024"):
    """
    获取基金重仓股
    akshare 为主，efinance 持仓接口不稳定故不做降级
    """
    try:
        df = ak.fund_portfolio_hold_em(symbol=fund_code, date=year)
        if df is not None and not df.empty:
            return df, "akshare"
    except Exception as e:
        logger.warning(f"akshare 持仓获取失败: {e}")

    # efinance 持仓接口名称随版本变化，尝试调用但不保证可用
    try:
        import efinance as ef
        if hasattr(ef.fund, 'get_port_info'):
            df = ef.fund.get_port_info(fund_code=fund_code)
            if df is not None and not df.empty:
                logger.info(f"efinance 降级获取 {fund_code} 持仓数据")
                return df, "efinance"
        else:
            logger.warning("当前 efinance 版本不支持 get_port_info，请升级或改用 akshare")
    except Exception as e:
        logger.warning(f"efinance 持仓获取失败: {e}")

    raise RuntimeError(f"无法获取基金 {fund_code} 的持仓数据，建议检查 akshare 接口是否可用")


def get_etf_hist(symbol, start_date=None, end_date=None, adjust="qfq"):
    """
    获取 ETF 历史行情，自动降级
    akshare(东方财富) -> akshare(新浪) -> baostock
    """
    # akshare 东方财富源
    try:
        df = ak.fund_etf_hist_em(
            symbol=symbol, period="daily", adjust=adjust,
            start_date=start_date, end_date=end_date
        )
        if df is not None and not df.empty:
            return df, "akshare_em"
    except Exception as e:
        logger.warning(f"akshare_em ETF 获取失败: {e}")

    # akshare 新浪源（东财不可达时降级，返回 date/open/high/low/close/volume/amount）
    try:
        sina_sym = ("sh" if symbol.startswith("5") else "sz") + symbol
        df = ak.fund_etf_hist_sina(symbol=sina_sym)
        if df is not None and not df.empty:
            # 按起止日期过滤
            df["date"] = pd.to_datetime(df["date"])
            if start_date:
                df = df[df["date"] >= pd.to_datetime(start_date)]
            if end_date:
                df = df[df["date"] <= pd.to_datetime(end_date)]
            return df, "akshare_sina"
    except Exception as e:
        logger.warning(f"akshare_sina ETF 获取失败: {e}")

    # baostock
    try:
        import baostock as bs
        bs_code = f"sh.{symbol}" if symbol.startswith("5") else f"sz.{symbol}"
        bs.login()
        # adjustflag: 1=后复权(hfq), 2=前复权(qfq), 3=不复权("")
        adjust_map = {"qfq": "2", "hfq": "1", "": "3"}
        bs_adjustflag = adjust_map.get(adjust, "3")
        rs = bs.query_history_k_data_plus(
            bs_code,
            "date,open,high,low,close,volume,amount",
            start_date=start_date, end_date=end_date,
            frequency="d", adjustflag=bs_adjustflag
        )
        data_list = []
        while (rs.error_code == '0') and rs.next():
            data_list.append(rs.get_row_data())
        bs.logout()
        if data_list:
            columns = rs.fields if rs.fields else [f"col_{i}" for i in range(len(data_list[0]))]
            return pd.DataFrame(data_list, columns=columns), "baostock"
    except Exception as e:
        logger.warning(f"baostock ETF 获取失败: {e}")

    raise RuntimeError(f"无法获取 ETF {symbol} 的历史行情")
```

### 4.2 接口变动应对

```python
def safe_call(func, *args, fallback=None, **kwargs):
    """安全调用，接口变动时返回 fallback"""
    try:
        result = func(*args, **kwargs)
        if result is not None:
            return result
    except (AttributeError, KeyError, TypeError) as e:
        logger.warning(f"接口调用失败（可能已变动）: {func.__name__} -> {e}")
    return fallback
```

### 4.3 版本固定建议

```bash
# 建议固定版本避免接口变动导致报错
# 请先通过以下命令查看当前最新版本号，再填入下方命令
#   pip index versions akshare
#   pip index versions yfinance
#   pip index versions efinance
#   pip index versions baostock
pip install akshare==<最新稳定版>
pip install yfinance==<最新稳定版>
pip install efinance==<最新稳定版>
pip install baostock==<最新稳定版>
```

> **重要**：akshare 接口命名和参数随版本变动频繁。安装后务必用 `pip show akshare` 确认版本，并通过 `dir(ak)` 或 `ak.fund_open_fund_info_em.__doc__` 核实接口是否与本文档描述一致。

---

## 五、美股 ETF 数据接口

### 5.1 yfinance（美股首选）

```python
def demo_yfinance_us_etf():
    """yfinance 美股 ETF 示例（需 pip install yfinance）。"""
    import yfinance as yf
    # 方式一：download 批量下载
    data = yf.download("SPY", start="2023-01-01", end="2024-12-31")
    # 多只一起下载
    data = yf.download(["SPY", "QQQ", "IVV"], start="2023-01-01")
    # 方式二：Ticker 对象（可获取基金详情）
    spy = yf.Ticker("SPY")
    hist = spy.history(period="1y")     # 历史行情
    info = spy.info                      # 基金信息（费率、规模、跟踪指数等）
    dividends = spy.dividends            # 分红记录
    splits = spy.splits                  # 拆分记录
    return hist, info
```

### 5.2 akshare 获取美股 ETF（备选）

```python
def demo_akshare_us_etf():
    """akshare 美股 ETF 示例（历史行情用新浪源，实时行情用东财源）。"""
    import akshare as ak
    # 美股 ETF 历史行情（新浪源）
    spy = ak.stock_us_daily(symbol="SPY", adjust="qfq")
    # 返回字段：date, open, high, low, close, volume
    # 美股实时行情（东方财富源）
    us_all = ak.stock_us_spot_em()
    return spy, us_all
```

### 常见美股 ETF 代码

| 代码 | 名称 | 跟踪指数 |
|------|------|----------|
| SPY | SPDR标普500 ETF | S&P 500 |
| QQQ | 纳指100 ETF | Nasdaq 100 |
| IVV / VOO | iShares/Vanguard标普500 | S&P 500 |
| VEA | 发达市场 ETF | MSCI EAFE |
| VWO | 新兴市场 ETF | MSCI Emerging Markets |
| AGG | 综合债券 ETF | Bloomberg US Agg Bond |

---

## 六、港股 ETF 数据接口

### 6.1 yfinance（港股首选）

```python
def demo_yfinance_hk_etf():
    """yfinance 港股 ETF 示例（需 pip install yfinance）。"""
    import yfinance as yf
    # 港股代码格式：数字 + .HK 后缀
    data = yf.download("2800.HK", start="2023-01-01", end="2024-12-31")
    # Ticker 方式
    tracker = yf.Ticker("2800.HK")
    hist = tracker.history(period="1y")
    info = tracker.info
    return hist, info
```

### 6.2 akshare 获取港股 ETF（备选）

```python
def demo_akshare_hk_etf():
    """akshare 港股 ETF 示例（历史行情用新浪源，实时行情用东财源）。"""
    import akshare as ak
    # 港股 ETF 历史行情（新浪源，纯数字代码）
    tracker = ak.stock_hk_daily(symbol="02800", adjust="hfq")
    # 返回字段：date, open, high, low, close, volume
    # 港股实时行情（东方财富源）
    hk_all = ak.stock_hk_spot_em()
    return tracker, hk_all
```

### 常见港股 ETF 代码

| yfinance 代码 | akshare 代码 | 名称 | 跟踪指数 |
|---------------|-------------|------|----------|
| 2800.HK | 02800 | 盈富基金 | 恒生指数 |
| 2833.HK | 02833 | 恒生中国企业 ETF | 恒生中国企业指数 |
| 3140.HK | 03140 | 恒生指数 ETF | 恒生指数 |

---

## 七、统一数据获取封装（跨市场）

```python
import akshare as ak
import pandas as pd
import logging

# yfinance 为美股/港股可选数据源，缺失时不阻断加载，仅在实际调用时 import（lazy）
logger = logging.getLogger(__name__)


def get_fund_data(symbol, start_date=None, end_date=None, market=None):
    """
    跨市场基金数据统一获取函数
    自动识别市场并选择最佳数据源

    symbol: 基金/ETF 代码
        - 中国基金：6位数字（如 "005827"）
        - 美股 ETF：字母代码（如 "SPY"）
        - 港股 ETF：数字代码（如 "02800" 或 "2800.HK"）
    market: 可选，手动指定 "CN"/"US"/"HK"，不指定则自动推断
    """
    # 自动推断市场
    if market is None:
        if symbol.isalpha():
            market = "US"
        elif ".HK" in symbol.upper():
            market = "HK"
        elif symbol.isdigit() and len(symbol) == 6:
            market = "CN"
        elif symbol.isdigit():
            market = "HK"  # 港股纯数字代码
        else:
            market = "CN"  # 默认中国

    if market == "CN":
        return _get_cn_fund(symbol, start_date, end_date)
    elif market == "US":
        return _get_us_fund(symbol, start_date, end_date)
    elif market == "HK":
        return _get_hk_fund(symbol, start_date, end_date)
    else:
        raise ValueError(f"不支持的市场类型: {market}")


def _get_cn_fund(symbol, start_date, end_date):
    """获取中国基金数据"""
    try:
        df = ak.fund_open_fund_info_em(symbol=symbol, indicator="单位净值走势")
        if df is not None and not df.empty:
            df["净值日期"] = pd.to_datetime(df["净值日期"])
            if start_date:
                df = df[df["净值日期"] >= pd.Timestamp(start_date)]
            if end_date:
                df = df[df["净值日期"] <= pd.Timestamp(end_date)]
            return df, "akshare"
    except Exception as e:
        logger.warning(f"akshare 获取中国基金失败: {e}")
    raise RuntimeError(f"无法获取中国基金 {symbol} 的数据")


def _get_us_fund(symbol, start_date, end_date):
    """获取美股 ETF 数据"""
    # yfinance 首选（lazy import，未安装则跳过）
    try:
        import yfinance as yf
        df = yf.download(symbol, start=start_date, end=end_date, progress=False)
        if df is not None and not df.empty:
            return df, "yfinance"
    except Exception as e:
        logger.warning(f"yfinance 获取美股 ETF 失败: {e}")

    # akshare 备选
    try:
        df = ak.stock_us_daily(symbol=symbol, adjust="qfq")
        if df is not None and not df.empty:
            return df, "akshare"
    except Exception as e:
        logger.warning(f"akshare 获取美股 ETF 失败: {e}")

    raise RuntimeError(f"无法获取美股 ETF {symbol} 的数据")


def _get_hk_fund(symbol, start_date, end_date):
    """获取港股 ETF 数据"""
    # 统一代码格式：yfinance 用 2800.HK，akshare 用 02800
    symbol_upper = symbol.upper()
    yf_code = symbol_upper if symbol_upper.endswith(".HK") else f"{symbol_upper}.HK"

    ak_code = symbol.replace(".HK", "").upper().lstrip("0") if ".HK" in symbol.upper() else symbol
    if len(ak_code) < 5:
        ak_code = ak_code.zfill(5)

    # yfinance 首选（lazy import，未安装则跳过）
    try:
        import yfinance as yf
        df = yf.download(yf_code, start=start_date, end=end_date, progress=False)
        if df is not None and not df.empty:
            return df, "yfinance"
    except Exception as e:
        logger.warning(f"yfinance 获取港股 ETF 失败: {e}")

    # akshare 备选
    try:
        df = ak.stock_hk_daily(symbol=ak_code, adjust="hfq")
        if df is not None and not df.empty:
            return df, "akshare"
    except Exception as e:
        logger.warning(f"akshare 获取港股 ETF 失败: {e}")

    raise RuntimeError(f"无法获取港股 ETF {symbol} 的数据")
```
