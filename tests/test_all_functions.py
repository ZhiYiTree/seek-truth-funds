# -*- coding: utf-8 -*-
"""
端到端测试台：从 references/*.md 提取所有 python 代码块，exec 到共享命名空间，
然后对每个关键函数做冒烟测试。保证测的就是文档源码，不是手抄副本。

用法: python tests/test_all_functions.py
退出码 0=全绿, 1=有失败
"""
import sys, os, re, traceback, importlib.util
from pathlib import Path

REPO = str(Path(__file__).resolve().parents[1])
REF_DIR = os.path.join(REPO, "references")
MD_FILES = [
    "data-sources.md",
    "analysis-methods.md",
    "fund-screening.md",
    "backtest-guide.md",
    "routing-guide.md",
]

def extract_python_blocks(md_path):
    """从一个 md 文件提取所有 ```python ... ``` 代码块的纯文本。"""
    with open(md_path, encoding="utf-8") as f:
        text = f.read()
    # 匹配 ```python ... ``` （非贪婪），也兼容 ``` py
    blocks = re.findall(r"```python\n(.*?)```", text, re.DOTALL)
    if not blocks:
        blocks = re.findall(r"```\s*\n(.*?)```", text, re.DOTALL)
    return blocks

def load_all_functions():
    """把所有 md 的 python 代码块 exec 到一个共享命名空间。"""
    ns = {"__name__": "extracted"}
    # backtrader 元类通过 sys.modules[cls.__module__] 取模块，须把命名空间注册进去，
    # 否则 FundData 等类的 __module__='extracted' 在 sys.modules 中找不到而抛 KeyError。
    sys.modules["extracted"] = ns
    # 预置常用 import
    prelude = (
        "import akshare as ak\n"
        "import pandas as pd\n"
        "import numpy as np\n"
        "from datetime import datetime, timedelta\n"
    )
    exec(prelude, ns)
    total_blocks, failed_blocks = 0, []
    for md in MD_FILES:
        path = os.path.join(REF_DIR, md)
        if not os.path.exists(path):
            continue
        for i, block in enumerate(extract_python_blocks(path)):
            total_blocks += 1
            try:
                exec(block, ns)
            except Exception as e:
                failed_blocks.append((md, i, repr(e)[:200]))
    return ns, total_blocks, failed_blocks

# ---------------- 冒烟测试用例 ----------------
# 每条: (函数名, 调用参数 dict, 是否需要联网)
# 用真实基金 005827 易方达蓝筹 / 510300 沪深300ETF

TEST_CASES = [
    # --- 净值/业绩 ---
    ("get_nav_history",        {"fund_code": "005827"}, True),
    ("analyze_nav",            {"fund_code": "005827"}, True),
    ("period_returns",         {"fund_code": "005827"}, True),
    ("full_performance",       {"fund_code": "005827"}, True),
    ("get_peer_rank",          {"fund_code": "005827"}, True),
    # --- 持仓 ---
    ("analyze_holdings",       {"fund_code": "005827"}, True),
    ("analyze_industry_allocation", {"fund_code": "005827"}, True),
    ("track_holdings_change",  {"fund_code": "005827"}, True),
    # --- ETF ---
    ("get_etf_realtime",       {}, True),
    ("get_etf_detail",         {"symbol": "510300"}, True),
    ("analyze_etf_premium",    {"symbol": "510300", "days": 10}, True),
    ("calculate_tracking_error", {"etf_symbol": "510300", "index_symbol": "000300", "days": 30}, True),
    # --- 经理 ---
    ("get_fund_manager_info",  {"fund_code": "005827"}, True),
    ("analyze_manager_performance", {"fund_codes": ["005827"]}, True),
    # --- 分红/拆分/规模 ---
    ("get_dividend_history",   {"fund_code": "005827"}, True),
    ("get_split_history",      {"fund_code": "005827"}, True),
    ("analyze_fund_scale",     {"fund_code": "005827"}, True),
    # --- 筛选 ---
    ("fund_score",             {"fund_code": "005827"}, True),
    ("compare_peer_funds",     {"fund_codes": ["005827", "005828"], "benchmark": "沪深300"}, True),
    ("screen_theme_funds",     {"keyword": "新能源", "top_n": 3}, True),
    # --- 回测 ---
    ("simulate_dca",           {"fund_code": "005827", "start_date": "20230101", "end_date": "20231231", "amount": 1000}, True),
    ("compare_dca_freq",       {"fund_code": "005827", "start_date": "20230101", "end_date": "20231231"}, True),
    ("dca_with_stop_profit",   {"fund_code": "005827", "start_date": "20230101", "end_date": "20231231", "target_return": 0.20}, True),
    ("backtest_portfolio",     {"fund_weights": {"005827": 0.6, "510300": 0.4}, "start_date": "20230101", "end_date": "20231231"}, True),
    ("load_fund_to_bt",        {"fund_code": "005827", "start_date": "20230101", "end_date": "20231231"}, True),
    ("run_dca_backtest",       {"fund_code": "005827", "start_date": "20230101", "end_date": "20231231"}, True),
    # --- 路由 ---
    ("find_fund_code",         {"keyword": "易方达蓝筹"}, True),
    # --- data-sources 通用 ---
    ("get_fund_nav",           {"fund_code": "005827"}, True),
    ("get_etf_hist",           {"symbol": "510300", "start_date": "20230101", "end_date": "20230131"}, True),
]

def main():
    print("=" * 72)
    print("阶段 0: 加载所有函数（从 markdown 源码提取）")
    print("=" * 72)
    ns, total, failed = load_all_functions()
    print(f"共提取 {total} 个代码块，加载失败 {len(failed)} 个")
    for md, i, err in failed:
        print(f"  [LOAD FAIL] {md} block#{i}: {err}")

    available = [name for name, _, _ in TEST_CASES if name in ns]
    missing = [name for name, _, _ in TEST_CASES if name not in ns]
    print(f"\n待测函数 {len(TEST_CASES)} 个：可用 {len(available)}，缺失 {len(missing)}")
    if missing:
        print("  缺失:", missing)

    print("\n" + "=" * 72)
    print("阶段 1: 逐函数冒烟测试")
    print("=" * 72)
    results = {"pass": [], "fail": [], "skip": []}
    # 允许返回空结果的函数（空是合法数据事实，如基金无拆分记录）
    EMPTY_OK = {"get_split_history", "get_dividend_history"}
    for name, kwargs, need_net in TEST_CASES:
        if name not in ns:
            results["skip"].append((name, "函数未定义"))
            continue
        tag = f"[NET]" if need_net else f"[LOCAL]"
        print(f"\n>>> {tag} {name}({kwargs})")
        try:
            r = ns[name](**kwargs)
            # 简单结果校验
            if name in EMPTY_OK:
                ok = r is not None  # 空表也算通过（数据事实）
            elif hasattr(r, "empty"):
                ok = not r.empty
            elif isinstance(r, (list, tuple, dict, str)):
                ok = len(r) > 0
            else:
                ok = r is not None
            if ok:
                results["pass"].append(name)
                print(f"    PASS  类型={type(r).__name__} 形状/长度={_shape(r)}")
            else:
                results["fail"].append((name, "返回空结果"))
                print(f"    FAIL  返回空: {r}")
        except Exception as e:
            results["fail"].append((name, repr(e)[:300]))
            print(f"    FAIL  {repr(e)[:200]}")
            # 打印精简 traceback
            tb = traceback.format_exc().splitlines()
            for line in tb[-4:]:
                print("      " + line)

    print("\n" + "=" * 72)
    print("汇总")
    print("=" * 72)
    print(f"PASS: {len(results['pass'])}  -> {results['pass']}")
    print(f"FAIL: {len(results['fail'])}  -> {[n for n,_ in results['fail']]}")
    print(f"SKIP: {len(results['skip'])}  -> {[n for n,_ in results['skip']]}")
    print("\n失败详情:")
    for n, err in results["fail"]:
        print(f"  - {n}: {err}")
    sys.exit(0 if not results["fail"] and not results["skip"] else 1)

def _shape(r):
    if hasattr(r, "shape"):
        return r.shape
    if isinstance(r, (list, tuple)):
        return len(r)
    if isinstance(r, dict):
        return len(r)
    return "-"

if __name__ == "__main__":
    main()
