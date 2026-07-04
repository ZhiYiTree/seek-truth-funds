#!/usr/bin/env python3
"""Release-candidate checks for seek-truth-funds."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def run(label: str, command: list[str]) -> bool:
    print(f"\n=== {label} ===")
    result = subprocess.run(command, cwd=ROOT)
    print(f"{label}: {'PASS' if result.returncode == 0 else 'FAIL'}")
    return result.returncode == 0


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--online", action="store_true", help="also run live third-party data-source tests")
    args = parser.parse_args()

    results = [
        run("offline product contracts", [sys.executable, str(ROOT / "tests" / "test_product_contracts.py")]),
    ]
    if args.online:
        results.extend([
            run("online function smoke tests", [sys.executable, str(ROOT / "tests" / "test_all_functions.py")]),
            run("online layered tests", [sys.executable, str(ROOT / "tests" / "test_layers.py")]),
        ])
    else:
        print("\nOnline tests skipped. Run with --online before publication when data sources are reachable.")

    passed = sum(results)
    print(f"\nRELEASE SUMMARY pass={passed} fail={len(results) - passed} online={args.online}")
    raise SystemExit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
