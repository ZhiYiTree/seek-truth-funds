#!/usr/bin/env python3
"""Offline product-contract tests. Uses only the Python standard library."""

from __future__ import annotations

import copy
import importlib.util
import json
import os
import py_compile
import re
import subprocess
import sys
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def assert_skill_contract() -> None:
    skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    assert skill.startswith("---\n")
    match = re.match(r"^---\n(.*?)\n---", skill, re.DOTALL)
    assert match, "invalid frontmatter"
    frontmatter = match.group(1)
    assert re.search(r"^name:\s*seek-truth-funds\s*$", frontmatter, re.MULTILINE)
    description = re.search(r"^description:\s*(.+)$", frontmatter, re.MULTILINE)
    assert description and 1 <= len(description.group(1).strip()) <= 1024
    assert len(skill.splitlines()) < 500

    referenced = set(re.findall(r"`([a-z0-9-]+\.md)`", skill))
    missing = [name for name in referenced if not (ROOT / "references" / name).exists() and not (ROOT / name).exists()]
    assert not missing, f"missing referenced files: {missing}"

    required = {
        "classic-works-methodology.md",
        "philosophy-core.md",
        "no-nonsense-macro-lens.md",
        "market-structure-execution-lens.md",
        "culture-incentive-lens.md",
        "integrated-purchase-workflow.md",
    }
    assert required.issubset({path.name for path in (ROOT / "references").glob("*.md")})

    unified = (ROOT / "references" / "classic-works-methodology.md").read_text(encoding="utf-8")
    for term in ("毛泽东思想", "邓小平", "陈云", "发展检验", "交换—比较—反复", "综合平衡", "具体条件", "主要矛盾", "生产与价值", "制度与行为", "金融与分配", "价格与执行", "实践复核"):
        assert term in unified, f"unified methodology missing: {term}"
    assert "第一篇：" not in unified, "methodology regressed to disconnected book-by-book chapters"


def valid_decision_card(gate) -> dict:
    data = copy.deepcopy(gate.TEMPLATE)
    data["fund"] = {"code": "510300", "name": "沪深300ETF", "type": "宽基ETF"}
    data["user_profile"] = {
        "horizon_months": 36,
        "max_drawdown": -0.20,
        "liquidity_need": "中",
        "existing_portfolio": [],
    }
    data["data"] = {
        "as_of": "2026-07-04",
        "nav_source": "test-fixture",
        "holdings_as_of": "2026-Q2",
        "benchmark": "沪深300",
    }
    data["philosophy"] = {
        "main_contradiction": "价格与盈利修复",
        "principal_aspect": "盈利修复",
        "internal_causes": ["低费率"],
        "external_causes": ["政策执行"],
        "transition_threshold": "盈利连续下修",
    }
    data["unified_method"] = {
        "concrete_conditions": "三年资金，宽基核心仓，最大回撤20%",
        "development_test": "成分企业生产率、利润和居民收入能够验证",
        "reform_stage": "政策已从试点进入执行验证",
        "value_creation": "成分企业生产率和盈利增长",
        "value_realization": "终端需求、收入与经营现金流验证",
        "institutional_incentives": "被动跟踪、低费率、规则透明",
        "financial_constraint": "信用与市场流动性不得显著收紧",
        "comprehensive_balance": "财政、信用、有效供给和外汇约束可承受",
        "fund_mapping": "盈利与估值变化经指数权重映射到基金净值",
        "strongest_counterevidence": "盈利下修且估值仍处高位",
    }
    data["transmission"] = {
        "policy_stage": "execution",
        "chain": ["政策", "盈利", "净值"],
        "bottleneck_layers": [],
    }
    data["manager"] = {"selected_lenses": ["量化纪律"], "evidence": ["跟踪误差"]}
    data["quant"] = {
        "period_return": 0.10,
        "max_drawdown": -0.12,
        "volatility": 0.18,
        "excess_return": 0.0,
        "fees": 0.005,
    }
    data["scenarios"] = [
        {"name": "bull", "probability": 0.2, "return_range": "10%~20%", "conditions": ["盈利上修"], "invalidation": "盈利下修"},
        {"name": "base", "probability": 0.6, "return_range": "0%~10%", "conditions": ["盈利平稳"], "invalidation": "盈利下修"},
        {"name": "bear", "probability": 0.2, "return_range": "-20%~0%", "conditions": ["盈利下修"], "invalidation": "政策加码"},
    ]
    data["decision"] = {
        "grade": "优先研究",
        "portfolio_role": "核心",
        "alternatives": ["同类低费率ETF"],
        "invalidation": ["盈利下修"],
        "review_date": "2026-10-04",
    }
    data["evidence"] = [
        {"claim": "持仓匹配", "level": "strong", "source": "基金定期报告", "date": "2026-06-30"},
        {"claim": "费用可比", "level": "medium", "source": "基金合同", "date": "2026-07-04"},
    ]
    return data


def assert_decision_gate() -> None:
    gate = load_module("decision_gate", ROOT / "scripts" / "decision_gate.py")
    good = gate.validate(valid_decision_card(gate))
    assert good["pass"] and good["critical_count"] == 0
    bad = gate.validate(gate.TEMPLATE)
    assert not bad["pass"] and bad["critical_count"] >= 10


def assert_reflection_loop() -> None:
    script = ROOT / "scripts" / "reflection_log.py"
    with tempfile.TemporaryDirectory(prefix="fund-skill-test-") as temp:
        env = os.environ.copy()
        env["SEEK_TRUTH_FUNDS_STATE_DIR"] = temp
        record = subprocess.run(
            [
                sys.executable, str(script), "record", "--fund", "510300", "--benchmark", "000300",
                "--horizon-days", "90", "--call", "outperform", "--probability", "0.6",
                "--thesis", "offline contract test", "--invalidation", "evidence reverses",
            ],
            check=True, capture_output=True, text=True, encoding="utf-8", env=env,
        )
        analysis_id = json.loads(record.stdout)["id"]
        subprocess.run(
            [
                sys.executable, str(script), "close", "--id", analysis_id,
                "--fund-return", "0.08", "--benchmark-return", "0.05",
            ],
            check=True, capture_output=True, text=True, encoding="utf-8", env=env,
        )
        summary = subprocess.run(
            [sys.executable, str(script), "summary"],
            check=True, capture_output=True, text=True, encoding="utf-8", env=env,
        )
        payload = json.loads(summary.stdout)
        assert payload["records"] == 1 and payload["closed"] == 1


def assert_python_and_portability() -> None:
    for path in list((ROOT / "scripts").glob("*.py")) + list((ROOT / "tests").glob("*.py")):
        py_compile.compile(str(path), doraise=True)
    forbidden = "C:" + "\\Users\\Administrator"
    for path in ROOT.rglob("*"):
        if path.is_file() and path.suffix in {".py", ".md", ".yaml", ".txt"}:
            text = path.read_text(encoding="utf-8", errors="replace")
            assert forbidden not in text, f"hard-coded developer path in {path}"


def main() -> None:
    checks = [
        ("skill contract", assert_skill_contract),
        ("decision gate", assert_decision_gate),
        ("reflection loop", assert_reflection_loop),
        ("python and portability", assert_python_and_portability),
    ]
    failures = []
    for name, check in checks:
        try:
            check()
            print(f"PASS {name}")
        except Exception as exc:
            failures.append((name, repr(exc)))
            print(f"FAIL {name}: {exc}")
    print(f"SUMMARY pass={len(checks) - len(failures)} fail={len(failures)}")
    raise SystemExit(1 if failures else 0)


if __name__ == "__main__":
    main()
