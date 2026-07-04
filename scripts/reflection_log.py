#!/usr/bin/env python3
"""Append-only forecast journal and gated learning rules for fund analysis."""

from __future__ import annotations

import argparse
import json
import os
import statistics
import sys
import uuid
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path


STATE_DIR = Path(
    os.environ.get("SEEK_TRUTH_FUNDS_STATE_DIR")
    or os.environ.get("CHINA_FUND_STATE_DIR")  # Legacy compatibility.
    or Path.home() / ".seek-truth-funds"
)
LOG_PATH = STATE_DIR / "reflections.jsonl"
RULES_PATH = STATE_DIR / "learned-rules.jsonl"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def append_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8", newline="\n") as handle:
        handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")


def load_jsonl(path: Path) -> list[dict]:
    if not path.exists():
        return []
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if not line.strip():
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise SystemExit(f"{path}:{line_no}: invalid JSON: {exc}") from exc
    return rows


def split_pipe(value: str | None) -> list[str]:
    return [item.strip() for item in (value or "").split("|") if item.strip()]


def records_and_closures() -> tuple[dict[str, dict], dict[str, dict]]:
    records: dict[str, dict] = {}
    closures: dict[str, dict] = {}
    for event in load_jsonl(LOG_PATH):
        if event.get("event") == "record":
            records[event["id"]] = event
        elif event.get("event") == "close":
            closures[event["id"]] = event
    return records, closures


def cmd_record(args: argparse.Namespace) -> None:
    if not 0 <= args.probability <= 1:
        raise SystemExit("--probability must be between 0 and 1")
    payload = {
        "event": "record",
        "id": str(uuid.uuid4()),
        "created_at": now_iso(),
        "as_of": args.as_of,
        "fund": args.fund,
        "benchmark": args.benchmark,
        "horizon_days": args.horizon_days,
        "call": args.call,
        "probability": args.probability,
        "thesis": args.thesis,
        "policy_stage": args.policy_stage,
        "evidence": split_pipe(args.evidence),
        "triggers": split_pipe(args.triggers),
        "invalidation": args.invalidation,
        "review_due": args.review_due,
    }
    append_json(LOG_PATH, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def cmd_close(args: argparse.Namespace) -> None:
    records, closures = records_and_closures()
    if args.id not in records:
        raise SystemExit(f"unknown analysis id: {args.id}")
    if args.id in closures:
        raise SystemExit(f"analysis already closed: {args.id}")
    excess = args.fund_return - args.benchmark_return
    call = records[args.id]["call"]
    correct = (call == "outperform" and excess > 0) or (call == "underperform" and excess < 0)
    if call == "neutral":
        correct = abs(excess) <= args.neutral_band
    payload = {
        "event": "close",
        "id": args.id,
        "closed_at": now_iso(),
        "fund_return": args.fund_return,
        "benchmark_return": args.benchmark_return,
        "excess_return": excess,
        "max_drawdown": args.max_drawdown,
        "policy_realized": args.policy_realized,
        "correct": bool(correct),
        "error_tags": [tag.strip() for tag in args.error_tags.split(",") if tag.strip()],
        "notes": args.notes,
    }
    append_json(LOG_PATH, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def cmd_summary(_: argparse.Namespace) -> None:
    records, closures = records_and_closures()
    closed = [(records[key], value) for key, value in closures.items() if key in records]
    if not closed:
        print("No closed analyses yet.")
        return
    hits = [int(close["correct"]) for _, close in closed]
    brier = [(record["probability"] - int(close["correct"])) ** 2 for record, close in closed]
    excess = [close["excess_return"] for _, close in closed]
    drawdowns = [close["max_drawdown"] for _, close in closed if close.get("max_drawdown") is not None]
    tags = Counter(tag for _, close in closed for tag in close.get("error_tags", []))
    report = {
        "records": len(records),
        "closed": len(closed),
        "open": len(records) - len(closed),
        "direction_hit_rate": sum(hits) / len(hits),
        "brier_score": statistics.fmean(brier),
        "average_excess_return": statistics.fmean(excess),
        "average_max_drawdown": statistics.fmean(drawdowns) if drawdowns else None,
        "top_error_tags": tags.most_common(),
        "stable_inference_allowed": len(closed) >= 10,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))


def cmd_promote(args: argparse.Namespace) -> None:
    records, closures = records_and_closures()
    evidence_ids = list(dict.fromkeys(args.evidence_ids))
    if len(evidence_ids) < 3:
        raise SystemExit("at least 3 unique --evidence-ids are required")
    missing = [key for key in evidence_ids if key not in records or key not in closures]
    if missing:
        raise SystemExit(f"evidence ids must exist and be closed: {', '.join(missing)}")
    funds = {records[key]["fund"] for key in evidence_ids}
    dates = {records[key]["as_of"] for key in evidence_ids}
    if len(funds) < 2 and len(dates) < 2:
        raise SystemExit("evidence must span at least two funds or two analysis dates")
    payload = {
        "id": str(uuid.uuid4()),
        "promoted_at": now_iso(),
        "rule": args.rule,
        "because": args.because,
        "boundary": args.boundary,
        "evidence_ids": evidence_ids,
    }
    append_json(RULES_PATH, payload)
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def cmd_rules(_: argparse.Namespace) -> None:
    rules = load_jsonl(RULES_PATH)
    if not rules:
        print("No promoted rules yet.")
        return
    print(json.dumps(rules, ensure_ascii=False, indent=2))


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    record = sub.add_parser("record")
    record.add_argument("--fund", required=True)
    record.add_argument("--benchmark", required=True)
    record.add_argument("--horizon-days", type=int, required=True)
    record.add_argument("--call", choices=["outperform", "underperform", "neutral"], required=True)
    record.add_argument("--probability", type=float, required=True)
    record.add_argument("--thesis", required=True)
    record.add_argument("--as-of", default=date.today().isoformat())
    record.add_argument("--policy-stage", choices=["direction", "tool", "resource", "execution", "operation", "nav"], default="direction")
    record.add_argument("--evidence", default="")
    record.add_argument("--triggers", default="")
    record.add_argument("--invalidation", required=True)
    record.add_argument("--review-due")
    record.set_defaults(func=cmd_record)

    close = sub.add_parser("close")
    close.add_argument("--id", required=True)
    close.add_argument("--fund-return", type=float, required=True, help="decimal return, e.g. 0.08")
    close.add_argument("--benchmark-return", type=float, required=True)
    close.add_argument("--max-drawdown", type=float)
    close.add_argument("--policy-realized", choices=["yes", "partial", "no", "unknown"], default="unknown")
    close.add_argument("--neutral-band", type=float, default=0.02)
    close.add_argument("--error-tags", default="")
    close.add_argument("--notes", default="")
    close.set_defaults(func=cmd_close)

    summary = sub.add_parser("summary")
    summary.set_defaults(func=cmd_summary)

    promote = sub.add_parser("promote")
    promote.add_argument("--rule", required=True)
    promote.add_argument("--because", required=True)
    promote.add_argument("--boundary", required=True)
    promote.add_argument("--evidence-ids", nargs="+", required=True)
    promote.set_defaults(func=cmd_promote)

    rules = sub.add_parser("rules")
    rules.set_defaults(func=cmd_rules)
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
