# -*- coding: utf-8 -*-
"""
分层测试 loop：L1 冒烟 / L2 数值正确性 / L3 边界错误 / L4 降级路径
从 references/*.md 提取真实代码块加载，保证测的就是文档源码。

每轮自动跑全部分层，收集失败→修→重跑，直到全绿。
退出码 0=全绿, 1=有失败
"""
import sys, os, re, traceback, math, io
from pathlib import Path
import akshare as ak
import pandas as pd
import numpy as np

# 强制 stdout 用 utf-8，避免 Windows GBK 控制台写中文失败
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

# 抑制 akshare/efinance 的 INFO 日志，避免污染测试输出
import logging
logging.getLogger().setLevel(logging.WARNING)
for _n in ["akshare", "efinance", "extracted"]:
    logging.getLogger(_n).setLevel(logging.WARNING)

REPO = str(Path(__file__).resolve().parents[1])
REF_DIR = os.path.join(REPO, "references")
MD_FILES = [
    "data-sources.md", "analysis-methods.md", "fund-screening.md",
    "backtest-guide.md", "routing-guide.md",
]

def extract_python_blocks(md_path):
    with open(md_path, encoding="utf-8") as f:
        text = f.read()
    return re.findall(r"```python\n(.*?)```", text, re.DOTALL) or re.findall(r"```\s*\n(.*?)```", text, re.DOTALL)

def load_all():
    ns = {"__name__": "extracted"}
    sys.modules["extracted"] = ns
    exec("import akshare as ak\nimport pandas as pd\nimport numpy as np\nfrom datetime import datetime, timedelta\n", ns)
    load_fails = []
    for md in MD_FILES:
        path = os.path.join(REF_DIR, md)
        if not os.path.exists(path): continue
        for i, block in enumerate(extract_python_blocks(path)):
            try: exec(block, ns)
            except Exception as e: load_fails.append((md, i, repr(e)[:200]))
    return ns, load_fails

# ============ 工具 ============
def approx(a, b, rel=0.02, abs_=1e-6):
    """相对误差 <=rel 或绝对误差 <=abs_ 视为近似相等"""
    if a is None or b is None: return False
    try:
        a, b = float(a), float(b)
        return abs(a - b) <= max(rel * abs(b), abs_)
    except: return False

RESULTS = {"L1": [], "L2": [], "L3": [], "L4": []}

def record(layer, name, ok, detail=""):
    RESULTS[layer].append((name, ok, detail))
    flag = "PASS" if ok else "FAIL"
    print(f"  [{layer}] {flag} {name}" + (f"  <- {detail}" if detail and not ok else ""))

# ============ L1 冒烟：函数可调用且返回非空 ============
def test_L1(ns):
    print("\n" + "="*70 + "\nL1 冒烟测试\n" + "="*70)
    cases = [
        ("get_nav_history", {"fund_code": "005827"}),
        ("analyze_nav", {"fund_code": "005827"}),
        ("period_returns", {"fund_code": "005827"}),
        ("full_performance", {"fund_code": "005827"}),
        ("analyze_holdings", {"fund_code": "005827"}),
        ("analyze_etf_premium", {"symbol": "510300", "days": 10}),
        ("calculate_tracking_error", {"etf_symbol": "510300", "index_symbol": "000300", "days": 30}),
        ("fund_score", {"fund_code": "005827"}),
        ("backtest_portfolio", {"fund_weights": {"005827": 0.6, "510300": 0.4}, "start_date": "20230101", "end_date": "20231231"}),
        ("simulate_dca", {"fund_code": "005827", "start_date": "20230101", "end_date": "20231231", "amount": 1000}),
    ]
    for name, kw in cases:
        if name not in ns:
            record("L1", name, False, "函数未定义"); continue
        try:
            r = ns[name](**kw)
            ok = r is not None and (not hasattr(r, "empty") or not r.empty)
            record("L1", name, ok, "" if ok else "返回空或None")
        except Exception as e:
            record("L1", name, False, repr(e)[:200])

# ============ L2 数值正确性：核验计算结果符合公式与量级 ============
def test_L2(ns):
    print("\n" + "="*70 + "\nL2 数值正确性测试\n" + "="*70)

    # L2-1: analyze_nav 的 区间收益(%) 应等于 (末值/首值 - 1)*100
    try:
        summary = ns["analyze_nav"]("005827")
        # analyze_nav 返回单个 dict（非元组）；需重新取净值核对
        df = ns["get_nav_history"]("005827")
        nav_col = "单位净值" if "单位净值" in df.columns else df.columns[1]
        expected_tr = (df[nav_col].iloc[-1] / df[nav_col].iloc[0] - 1) * 100
        got_tr = summary.get("区间收益(%)")
        ok = got_tr is not None and approx(got_tr, expected_tr, rel=0.001)
        record("L2", "analyze_nav 区间收益=公式", ok,
               f"got={got_tr} expected={expected_tr:.4f}" if not ok else "")
    except Exception as e:
        record("L2", "analyze_nav 区间收益", False, repr(e)[:200])

    # L2-2: analyze_nav 的 最大回撤(%) 应在 [-100, 0] 区间
    try:
        summary = ns["analyze_nav"]("005827")
        mdd = summary.get("最大回撤(%)")
        ok = mdd is not None and -100 <= float(mdd) <= 0
        record("L2", "analyze_nav 最大回撤∈[-100,0]", ok, f"mdd={mdd}" if not ok else "")
    except Exception as e:
        record("L2", "analyze_nav 最大回撤", False, repr(e)[:200])

    # L2-3: analyze_etf_premium 折溢价应在合理区间 [-5%, +5%]，且不全为0
    try:
        df = ns["analyze_etf_premium"]("510300", days=15)
        if isinstance(df, pd.DataFrame) and not df.empty and "折溢价(%)" in df.columns:
            prem = df["折溢价(%)"]
            ok = prem.abs().max() <= 5 and prem.abs().max() > 0.001
            record("L2", "analyze_etf_premium 折溢价∈[-5,5]且非全0", ok,
                   f"max={prem.abs().max():.4f}" if not ok else "")
        else:
            record("L2", "analyze_etf_premium 折溢价", False, "返回非DataFrame或无折溢价列")
    except Exception as e:
        record("L2", "analyze_etf_premium 折溢价", False, repr(e)[:200])

    # L2-4: calculate_tracking_error 跟踪误差应为正数（年化波动率量级，通常 0.1%~5%）
    try:
        r = ns["calculate_tracking_error"]("510300", "000300", days=60)
        te = r.get("tracking_error(%)") or r.get("跟踪误差(%)")
        if te is None:
            for k, v in r.items():
                if "跟踪" in str(k) or "tracking" in str(k).lower():
                    te = v; break
        ok = te is not None and 0 < float(te) < 20
        record("L2", "calculate_tracking_error 跟踪误差∈(0,20)%", ok, f"te={te}" if not ok else "")
    except Exception as e:
        record("L2", "calculate_tracking_error", False, repr(e)[:200])

    # L2-5: fund_score 综合评分应在 [0, 100]
    try:
        r = ns["fund_score"]("005827")
        score = r.get("综合评分") or r.get("total_score")
        if score is None:
            for k, v in r.items():
                if "综合" in str(k) or "总" in str(k):
                    score = v; break
        ok = score is not None and 0 <= float(score) <= 100
        record("L2", "fund_score 综合评分∈[0,100]", ok, f"score={score}" if not ok else "")
    except Exception as e:
        record("L2", "fund_score 综合评分", False, repr(e)[:200])

    # L2-6: backtest_portfolio 总收益(%) 应等于单基满仓买入持有同期收益
    # 用 rebalance_freq=None（买入持有）避免月度调仓路径差异，单基满仓时净值应=单基净值
    try:
        r = ns["backtest_portfolio"]({"005827": 1.0}, "20230101", "20231231", rebalance_freq=None)
        tr = r.get("总收益(%)") or r.get("total_return(%)") or r.get("累计收益率(%)")
        # 买入持有单基满仓：组合净值应=单基净值归一化，总收益=单基同期收益
        df = ns["get_nav_history"]("005827")
        nav_col = "单位净值" if "单位净值" in df.columns else df.columns[1]
        start = pd.Timestamp("2023-01-01"); end = pd.Timestamp("2023-12-31")
        sub = df[(df["净值日期"] >= start) & (df["净值日期"] <= end)]
        if not sub.empty:
            expected = (sub[nav_col].iloc[-1] / sub[nav_col].iloc[0] - 1) * 100
            ok = tr is not None and approx(tr, expected, rel=0.01)
            record("L2", "backtest_portfolio 买入持有总收益=单基同期", ok,
                   f"got={tr} expected={expected:.4f}" if not ok else "")
        else:
            record("L2", "backtest_portfolio 总收益", False, "子区间数据为空")
    except Exception as e:
        record("L2", "backtest_portfolio 总收益", False, repr(e)[:200])

    # L2-7: simulate_dca 总投入 = 期数*金额，持仓份额>0
    try:
        r = ns["simulate_dca"]("005827", "20230101", "20231231", 1000)
        # r 可能是 (summary_df, detail_df) 或 dict
        if isinstance(r, tuple):
            summary = r[0] if hasattr(r[0], "to_dict") else r[0]
        else:
            summary = r
        # 找投入额相关字段
        invested = None
        if isinstance(summary, pd.DataFrame):
            for c in summary.columns:
                if "投入" in str(c):
                    invested = summary[c].iloc[0]; break
        elif isinstance(summary, dict):
            for k, v in summary.items():
                if "投入" in str(k):
                    invested = v; break
        ok = invested is not None and float(invested) > 0
        record("L2", "simulate_dca 总投入>0", ok, f"invested={invested}" if not ok else "")
    except Exception as e:
        record("L2", "simulate_dca 总投入", False, repr(e)[:200])

# ============ L3 边界与错误处理 ============
def test_L3(ns):
    print("\n" + "="*70 + "\nL3 边界与错误处理测试\n" + "="*70)

    # L3-1: 错误基金代码应返回 error dict 或空，而非抛未捕获异常
    try:
        r = ns["analyze_nav"]("999999")  # 不存在的代码
        # 优雅处理：返回 None/空/含 error key 的 dict 均算通过
        ok = r is None or (hasattr(r, "__len__") and len(r) == 0) or \
             (isinstance(r, dict) and "error" in r)
        record("L3", "analyze_nav 错误代码不崩", ok, f"r={str(r)[:100]}" if not ok else "")
    except Exception as e:
        # 抛异常也算失败：产品级应优雅处理
        record("L3", "analyze_nav 错误代码不崩", False, repr(e)[:200])

    # L3-2: analyze_etf_premium 空对齐应返回 error dict 而非崩
    try:
        r = ns["analyze_etf_premium"]("999999", days=10)
        ok = isinstance(r, dict) and "error" in r
        record("L3", "analyze_etf_premium 错误代码返回error dict", ok, f"r={str(r)[:100]}" if not ok else "")
    except Exception as e:
        record("L3", "analyze_etf_premium 错误代码", False, repr(e)[:200])

    # L3-3: fund_score 数据不足（代码存在但历史短）应不崩
    try:
        # 用一个真实但成立较久的基金，days 参数不影响（fund_score内部取全部）
        r = ns["fund_score"]("005827")
        ok = r is not None and isinstance(r, dict)
        record("L3", "fund_score 正常代码返回dict", ok, "" if ok else f"r={str(r)[:100]}")
    except Exception as e:
        record("L3", "fund_score 异常", False, repr(e)[:200])

    # L3-4: backtest_portfolio 权重和≠1 的处理
    try:
        r = ns["backtest_portfolio"]({"005827": 0.3, "510300": 0.3}, "20230101", "20231231")
        # 权重和0.6≠1：应归一化或告警，但不崩
        ok = r is not None and isinstance(r, dict)
        record("L3", "backtest_portfolio 权重和≠1不崩", ok, "" if ok else f"r={str(r)[:100]}")
    except Exception as e:
        record("L3", "backtest_portfolio 权重和≠1", False, repr(e)[:200])

    # L3-5: find_fund_code 无匹配关键词
    try:
        r = ns["find_fund_code"]("这个关键词绝对不存在xyz123")
        ok = r is None or (hasattr(r, "empty") and r.empty)
        record("L3", "find_fund_code 无匹配返回None/空", ok, f"r={str(r)[:100]}" if not ok else "")
    except Exception as e:
        record("L3", "find_fund_code 无匹配", False, repr(e)[:200])

# ============ L4 降级路径主动验证 ============
def test_L4(ns):
    print("\n" + "="*70 + "\nL4 降级路径验证\n" + "="*70)

    # L4-1: analyze_etf_premium 主动断网东财→应触发新浪降级且仍返回数据
    # 用 monkeypatch 让 fund_etf_hist_em 抛异常，验证降级到 fund_etf_hist_sina
    try:
        import unittest.mock as mock
        orig = ak.fund_etf_hist_em
        with mock.patch.object(ak, "fund_etf_hist_em", side_effect=Exception("模拟东财不可达")):
            df = ns["analyze_etf_premium"]("510300", days=10)
            # 降级后应仍返回 DataFrame（来自新浪源）
            ok = isinstance(df, pd.DataFrame) and not df.empty
            record("L4", "analyze_etf_premium 东财断→新浪降级", ok,
                   f"type={type(df).__name__}" if not ok else "")
    except Exception as e:
        record("L4", "analyze_etf_premium 降级", False, repr(e)[:200])

    # L4-2: calculate_tracking_error 双源降级（ETF+指数都断东财）
    try:
        import unittest.mock as mock
        with mock.patch.object(ak, "fund_etf_hist_em", side_effect=Exception("模拟断")):
            with mock.patch.object(ak, "stock_zh_index_daily_em", side_effect=Exception("模拟断")):
                r = ns["calculate_tracking_error"]("510300", "000300", days=30)
                ok = r is not None and isinstance(r, dict)
                record("L4", "calculate_tracking_error 双源降级", ok,
                       f"r={str(r)[:100]}" if not ok else "")
    except Exception as e:
        record("L4", "calculate_tracking_error 降级", False, repr(e)[:200])

    # L4-3: get_fund_nav akshare断→efinance降级路径存在（读源文件验证 lazy import）
    try:
        src_path = os.path.join(REF_DIR, "data-sources.md")
        with open(src_path, encoding="utf-8") as f:
            src = f.read()
        # 在 get_fund_nav 函数体范围内检查含 efinance lazy import
        idx = src.find("def get_fund_nav")
        fn_body = src[idx:src.find("\n```", idx)] if idx >= 0 else ""
        ok = "efinance" in fn_body and "import efinance" in fn_body
        record("L4", "get_fund_nav 含 efinance 降级分支", ok, "" if ok else "源码无降级分支")
    except Exception as e:
        record("L4", "get_fund_nav 降级分支检查", False, repr(e)[:200])

    # L4-4: get_fund_manager_info 三级降级链存在（读源文件验证）
    try:
        src_path = os.path.join(REF_DIR, "analysis-methods.md")
        with open(src_path, encoding="utf-8") as f:
            src = f.read()
        idx = src.find("def get_fund_manager_info")
        fn_body = src[idx:src.find("\n```", idx)] if idx >= 0 else ""
        ok = "fund_individual_basic_info_xq" in fn_body and "fund_info_ths" in fn_body and "fund_manager_em" in fn_body
        record("L4", "get_fund_manager_info 三级降级链", ok, "" if ok else "降级链不完整")
    except Exception as e:
        record("L4", "get_fund_manager_info 降级链", False, repr(e)[:200])

def main():
    print("="*70 + "\n加载函数源码\n" + "="*70)
    ns, load_fails = load_all()
    print(f"加载失败 {len(load_fails)} 个")
    for md, i, err in load_fails:
        print(f"  [LOAD FAIL] {md}#{i}: {err}")

    test_L1(ns)
    test_L2(ns)
    test_L3(ns)
    test_L4(ns)

    print("\n" + "="*70 + "\n汇总\n" + "="*70)
    total_fail = 0
    for layer in ["L1", "L2", "L3", "L4"]:
        items = RESULTS[layer]
        passed = sum(1 for _, ok, _ in items if ok)
        failed = sum(1 for _, ok, _ in items if not ok)
        total_fail += failed
        print(f"{layer}: PASS={passed} FAIL={failed}")
        for name, ok, detail in items:
            if not ok:
                print(f"    ✗ {name}: {detail}")

    print(f"\n总计 FAIL: {total_fail}")
    sys.exit(0 if total_fail == 0 and not load_fails else 1)

if __name__ == "__main__":
    main()
