# 故障排查与常见问题

本文档提供使用本 Skill 时可能遇到的问题及解决方案。

---

## 一、安装与环境问题

### Q1: `ImportError: No module named 'akshare'`

**原因**: akshare 未安装或未在当前 Python 环境中安装。

**解决**:
```bash
pip install akshare
# 如果使用虚拟环境，确保已激活
# python -m pip install akshare
```

### Q2: `ImportError: No module named 'efinance'`

**解决**: `pip install efinance`

### Q3: 安装 akshare 后导入报错 `ModuleNotFoundError`

**原因**: 可能是 Python 版本不兼容（akshare 要求 Python 3.8+）。

**排查**:
```bash
python --version  # 确认版本 >= 3.8
pip show akshare  # 查看安装信息
```

### Q4: backtrader 安装失败

**原因**: backtrader 在 Python 3.12+ 可能有兼容性问题。

**解决**:
```bash
# 方案一：降级到 Python 3.11
# 方案二：安装社区维护版
pip install backtrader2
```

---

## 二、数据获取问题

### Q5: `AttributeError: module 'akshare' has no attribute 'fund_rank_em'`

**原因**: akshare 版本更新导致接口更名。

**解决**: 使用 `data-sources.md` 或 `fund-screening.md` 中的安全封装函数 `safe_get_fund_rank()`，它会自动探测可用接口名。

```python
# 不要直接调用
# df = ak.fund_rank_em(symbol="混合型")  # 可能报错

# 用安全封装
from fund_screening import safe_get_fund_rank
df = safe_get_fund_rank("混合型")
```

### Q6: `fund_open_fund_info_em` 返回空 DataFrame

**可能原因**:
1. 基金代码输入错误
2. 基金已清盘或合并
3. 接口临时不可用

**排查步骤**:
```python
# 1. 确认基金代码存在
all_funds = ak.fund_open_fund_daily_em()
print(all_funds[all_funds["基金代码"] == "005827"])

# 2. 尝试 efinance 备选
import efinance as ef
df = ef.fund.get_quote_history("005827")
print(df.head())

# 3. 检查网络连接
import akshare as ak
print(ak.__version__)  # 确认版本
```

### Q7: `ef.fund.get_port_info` 报 AttributeError

**原因**: efinance 不同版本持仓接口名称不一致，`get_port_info` 可能不存在。

**解决**: 使用 `dir(ef.fund)` 查看当前版本可用方法，或改用 akshare 的 `fund_portfolio_hold_em`。

```python
# 查看 efinance 可用方法
import efinance as ef
print([m for m in dir(ef.fund) if not m.startswith('_')])

# 改用 akshare 获取持仓
import akshare as ak
holdings = ak.fund_portfolio_hold_em(symbol="005827", date="2024")
```

### Q8: baostock `query_history_k_data_plus` 返回空

**原因**: 场内基金代码前缀错误。

**解决**: 确认代码前缀规则：
- 上海 ETF: `sh.5` 开头（如 `sh.510300`）
- 深圳 ETF: `sz.15` 开头（如 `sz.159919`）
- 深圳 LOF: `sz.16` 开头（如 `sz.161725`）

```python
# 错误
rs = bs.query_history_k_data_plus("510300", ...)  # 缺少前缀

# 正确
rs = bs.query_history_k_data_plus("sh.510300", ...)
```

### Q9: 获取数据时频繁超时或被限流

**原因**: akshare 数据源为公共接口，高频调用会被限流。

**解决**:
```python
import time

# 批量获取时加入间隔
for code in fund_codes:
    try:
        df = ak.fund_open_fund_info_em(symbol=code, indicator="单位净值走势")
        # ... 处理数据
    except Exception as e:
        print(f"{code} 获取失败: {e}")
    time.sleep(1)  # 每次请求间隔 1 秒
```

---

## 三、计算与分析问题

### Q10: 年化收益显示"数据不足一年"

**原因**: 基金成立或数据范围不足 365 天，年化收益率无法计算（短数据年化会失真）。

**解决**: 这是预期行为。查看"区间收益(%)"指标代替年化收益，或扩大数据范围。

### Q11: 夏普比率显示"N/A"

**原因**: 年化收益为 None（数据不足一年）或年化波动率为 0。

**解决**: 确认数据是否充足（至少一年）。如果数据充足仍为 N/A，检查净值数据是否有异常值。

### Q12: `round(None, 2)` 报 TypeError

**原因**: 某些指标在数据不足时返回 None，直接 round 会报错。

**解决**: 所有指标输出都应做 None 判断：
```python
# 错误
"年化收益(%)": round(annual_return, 2)

# 正确
"年化收益(%)": round(annual_return, 2) if annual_return is not None else "数据不足一年"
```

### Q13: 最大回撤为 0 或正值

**原因**: 净值数据单调递增（无回撤），或数据排序错误。

**排查**:
```python
# 检查净值数据是否正确
print(df["单位净值"].describe())
print(df[["净值日期", "单位净值"]].head())
print(df[["净值日期", "单位净值"]].tail())

# 确认数据按日期升序排列
df = df.sort_values("净值日期").reset_index(drop=True)
```

### Q14: backtrader 回测策略中 `self.data.close[0]` 取不到数据

**原因**: PandasData 的 params 中字段映射设为 -1（表示不存在）。

**解决**: 确保字段映射指向正确的列名：
```python
class FundData(bt.feeds.PandasData):
    params = (
        ("datetime", None),
        ("open", "open"),      # 指定列名，不是 -1
        ("high", "high"),
        ("low", "low"),
        ("close", "close"),
        ("volume", "volume"),
        ("openinterest", -1),  # 只有不需要的字段才用 -1
    )
```

---

## 四、接口版本兼容性速查

| 接口名 | 市场 | 状态 | 备选方案 | 封装函数 |
|--------|------|------|----------|----------|
| `fund_open_fund_info_em` | 中国 | 稳定 | `ef.fund.get_quote_history` | `get_fund_nav()` |
| `fund_open_fund_daily_em` | 中国 | 稳定 | — | — |
| `fund_portfolio_hold_em` | 中国 | 稳定 | efinance 持仓接口（不稳定） | `get_fund_holdings()` |
| `fund_rank_em` | 中国 | 可能更名 | `fund_open_fund_daily_em` | `safe_get_fund_rank()` |
| `fund_portfolio_change_em` | 中国 | 可能更名 | 持仓快照对比 | `track_holdings_change()` |
| `fund_etf_hist_em` | 中国 | 稳定 | baostock | `get_etf_hist()` |
| `stock_zh_index_daily_em` | 中国 | 稳定 | — | — |
| `yf.download` / `yf.Ticker` | 美股/港股 | 稳定 | `ak.stock_us_daily` / `ak.stock_hk_daily` | `get_fund_data()` |
| `stock_us_daily` | 美股 | 稳定 | yfinance | `get_fund_data()` |
| `stock_hk_daily` | 港股 | 稳定 | yfinance | `get_fund_data()` |

> **通用排查方法**：遇到任何接口问题时，先用 `dir(ak)` 搜索包含 `fund` 的接口名，或用 `help(ak.接口名)` 查看参数说明。

---

## 五、美股港股专项问题

### Q15: yfinance 报 `JSONDecodeError` 或下载失败

**原因**: Yahoo Finance 接口偶有限流或地区限制。

**解决**:
```python
# 方案一：重试
import yfinance as yf
import time
for i in range(3):
    try:
        df = yf.download("SPY", start="2023-01-01", progress=False)
        if df is not None and not df.empty:
            break
    except Exception:
        time.sleep(2)

# 方案二：改用 akshare
import akshare as ak
df = ak.stock_us_daily(symbol="SPY", adjust="qfq")
```

### Q16: 港股 ETF 代码格式不确定

**说明**: 不同数据源的港股代码格式不同。

| 数据源 | 盈富基金代码 | 说明 |
|--------|-------------|------|
| yfinance | `2800.HK` 或 `02800.HK` | 两者均可，推荐 `2800.HK` |
| akshare | `02800` | 纯数字，5位补零 |

使用 `get_fund_data()` 封装函数可自动处理格式转换。

### Q17: 美股 ETF 列名与中国基金不一致

**说明**: yfinance 返回列名为英文（Open/High/Low/Close/Volume），akshare 中国基金为中文（净值日期/单位净值）。

**解决**: 统一适配为标准格式后再分析：
```python
# yfinance 数据适配
df, source = get_fund_data("SPY", market="US")
if source == "yfinance":
    df = df.reset_index()
    df = df.rename(columns={
        "Date": "净值日期",
        "Close": "单位净值",  # 用收盘价代替净值
    })
# 然后可复用 analyze_nav 等中国基金分析函数
```

### Q18: 跨市场对比时日期不对齐

**原因**: 美股、港股、A 股交易日历不同（节假日差异），数据日期无法完全对齐。

**解决**: 用 `pd.DataFrame` 按日期 join，`dropna()` 取交集：
```python
# 跨市场对比时按日期对齐
aligned = pd.DataFrame({"cn": cn_returns, "us": us_returns}).dropna()
```
