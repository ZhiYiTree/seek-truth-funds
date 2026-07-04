#!/usr/bin/env python3
"""Validate an integrated fund-selection decision card before publication."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path


TEMPLATE = {
    "fund": {"code": "", "name": "", "type": ""},
    "user_profile": {
        "horizon_months": None,
        "max_drawdown": None,
        "liquidity_need": "",
        "existing_portfolio": [],
    },
    "data": {
        "as_of": "",
        "nav_source": "",
        "holdings_as_of": "",
        "benchmark": "",
    },
    "philosophy": {
        "main_contradiction": "",
        "principal_aspect": "",
        "internal_causes": [],
        "external_causes": [],
        "transition_threshold": "",
    },
    "unified_method": {
        "concrete_conditions": "",
        "development_test": "",
        "reform_stage": "",
        "value_creation": "",
        "value_realization": "",
        "institutional_incentives": "",
        "financial_constraint": "",
        "comprehensive_balance": "",
        "fund_mapping": "",
        "strongest_counterevidence": "",
    },
    "transmission": {
        "policy_stage": "not_applicable",
        "chain": [],
        "bottleneck_layers": [],
    },
    "manager": {"selected_lenses": [], "evidence": []},
    "quant": {
        "period_return": None,
        "max_drawdown": None,
        "volatility": None,
        "excess_return": None,
        "fees": None,
    },
    "scenarios": [
        {"name": "bull", "probability": 0.2, "return_range": "", "conditions": [], "invalidation": ""},
        {"name": "base", "probability": 0.6, "return_range": "", "conditions": [], "invalidation": ""},
        {"name": "bear", "probability": 0.2, "return_range": "", "conditions": [], "invalidation": ""},
    ],
    "decision": {
        "grade": "数据不足",
        "portfolio_role": "",
        "alternatives": [],
        "invalidation": [],
        "review_date": "",
    },
    "evidence": [{"claim": "", "level": "strong", "source": "", "date": ""}],
}


def get_path(data: dict, path: str):
    value = data
    for key in path.split("."):
        if not isinstance(value, dict) or key not in value:
            return None
        value = value[key]
    return value


def missing(value) -> bool:
    return value is None or value == "" or value == [] or value == {}


def validate(data: dict) -> dict:
    critical: list[str] = []
    warnings: list[str] = []

    required = [
        "fund.code", "fund.name", "fund.type",
        "user_profile.horizon_months", "user_profile.max_drawdown", "user_profile.liquidity_need",
        "data.as_of", "data.nav_source", "data.holdings_as_of", "data.benchmark",
        "philosophy.main_contradiction", "philosophy.principal_aspect",
        "philosophy.transition_threshold", "decision.grade", "decision.review_date",
        "unified_method.concrete_conditions", "unified_method.value_creation",
        "unified_method.development_test", "unified_method.reform_stage",
        "unified_method.value_realization", "unified_method.institutional_incentives",
        "unified_method.financial_constraint", "unified_method.fund_mapping",
        "unified_method.comprehensive_balance",
        "unified_method.strongest_counterevidence",
    ]
    for path in required:
        if missing(get_path(data, path)):
            critical.append(f"missing required field: {path}")

    scenarios = data.get("scenarios", [])
    if len(scenarios) != 3 or {row.get("name") for row in scenarios} != {"bull", "base", "bear"}:
        critical.append("scenarios must contain bull, base, and bear")
    else:
        probabilities = [row.get("probability") for row in scenarios]
        if not all(isinstance(p, (int, float)) and 0 <= p <= 1 for p in probabilities):
            critical.append("scenario probabilities must be numbers between 0 and 1")
        elif not math.isclose(sum(probabilities), 1.0, abs_tol=1e-6):
            critical.append("scenario probabilities must sum to 1")
        for row in scenarios:
            if missing(row.get("conditions")) or missing(row.get("invalidation")):
                critical.append(f"scenario {row.get('name')} needs conditions and invalidation")

    decision = data.get("decision", {})
    if missing(decision.get("invalidation")):
        critical.append("decision.invalidation must contain at least one falsification condition")
    if missing(decision.get("alternatives")):
        warnings.append("decision.alternatives is empty; opportunity cost was not compared")
    if missing(decision.get("portfolio_role")):
        warnings.append("decision.portfolio_role is empty")

    evidence = data.get("evidence", [])
    valid_levels = {"strong", "medium", "weak"}
    for index, item in enumerate(evidence):
        if item.get("level") not in valid_levels:
            critical.append(f"evidence[{index}].level must be strong, medium, or weak")
        if any(missing(item.get(key)) for key in ("claim", "source", "date")):
            critical.append(f"evidence[{index}] needs claim, source, and date")
    if decision.get("grade") == "优先研究":
        strong_count = sum(item.get("level") == "strong" for item in evidence)
        if strong_count < 1:
            critical.append("优先研究 requires at least one strong evidence item")
        if len(evidence) < 2:
            critical.append("优先研究 requires at least two independent evidence items")

    quant = data.get("quant", {})
    for key in ("period_return", "max_drawdown", "volatility", "excess_return", "fees"):
        if quant.get(key) is None:
            warnings.append(f"quant.{key} is missing")

    transmission = data.get("transmission", {})
    if transmission.get("policy_stage") != "not_applicable" and missing(transmission.get("chain")):
        critical.append("policy analysis requires a non-empty transmission.chain")

    manager = data.get("manager", {})
    if missing(manager.get("selected_lenses")):
        warnings.append("no manager-thinking lens selected")
    if missing(manager.get("evidence")):
        warnings.append("manager quality lacks evidence")

    return {
        "pass": not critical,
        "critical_count": len(critical),
        "warning_count": len(warnings),
        "critical": critical,
        "warnings": warnings,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", nargs="?", type=Path)
    parser.add_argument("--template", action="store_true")
    args = parser.parse_args()
    if args.template:
        print(json.dumps(TEMPLATE, ensure_ascii=False, indent=2))
        return
    if args.input is None:
        parser.error("input is required unless --template is used")
    data = json.loads(args.input.read_text(encoding="utf-8"))
    result = validate(data)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    raise SystemExit(0 if result["pass"] else 1)


if __name__ == "__main__":
    main()
