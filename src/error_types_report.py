#!/usr/bin/env python3
"""
Error-type report from correctness.csv:
- injected (how many invalid cases of each type exist)
- found (how many were detected as invalid by a validator)
- has_path (how many invalid cases include a path to the bad field)

Input: <results_dir>/correctness.csv
Output:
  - docs/error_types_report.csv
  - docs/error_types_report.md (optional readable view)

Works for both builtin and synthetic.
For synthetic it also tries to extract a more specific "kind" from case name, e.g.:
  user_invalid_missing_id_12 -> kind=missing_id
  tree_invalid_deep_id_not_str_7_d5 -> kind=deep_id_not_str
"""

from __future__ import annotations

import argparse
import csv
import re
from collections import defaultdict
from pathlib import Path
from typing import Dict, Tuple


KIND_RE = re.compile(r"^(user|tree|graph)_invalid_(.+?)_\d+")


def extract_kind(case_name: str) -> str:
    m = KIND_RE.match(case_name)
    return m.group(2) if m else "-"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", required=True, help="Results directory (e.g., src/results/synthetic_final)")
    ap.add_argument("--out-csv", default="docs/error_types_report.csv", help="Output CSV path")
    ap.add_argument("--out-md", default="docs/error_types_report.md", help="Output Markdown path (optional)")
    args = ap.parse_args()

    results_dir = Path(args.results)
    corr_path = results_dir / "correctness.csv"
    if not corr_path.exists():
        raise SystemExit(f"Missing: {corr_path}")

    rows = []
    with corr_path.open("r", encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        for row in r:
            rows.append(row)

    # Expected columns (as in your correctness.csv):
    # validator, case, model, error_class, expected, got, match, message_len, has_path
    required = {"validator", "case", "model", "error_class", "expected", "got", "has_path"}
    if not required.issubset(set(rows[0].keys())):
        raise SystemExit(f"Unexpected columns in correctness.csv. Need at least: {sorted(required)}")

    # stats[(validator, model, error_class, kind)] = dict(injected=..., found=..., has_path=...)
    stats: Dict[Tuple[str, str, str, str], Dict[str, int]] = defaultdict(lambda: {"injected": 0, "found": 0, "has_path": 0})

    for row in rows:
        expected = int(row["expected"])
        if expected != 0:
            continue  # only invalid cases

        v = row["validator"]
        m = row["model"]
        cls = row["error_class"]          # injected/expected class
        case_name = row["case"]
        kind = extract_kind(case_name)

        got = int(row["got"])             # 0 = invalid, 1 = valid
        has_path = int(row["has_path"])   # 1/0

        key = (v, m, cls, kind)
        stats[key]["injected"] += 1
        if got == 0:
            stats[key]["found"] += 1
            stats[key]["has_path"] += has_path

    out_csv = Path(args.out_csv)
    out_csv.parent.mkdir(parents=True, exist_ok=True)

    # Write CSV
    with out_csv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["validator", "model", "error_class", "kind", "injected", "found", "found_pct", "has_path", "has_path_pct"])
        for (v, m, cls, kind), d in sorted(stats.items()):
            injected = d["injected"]
            found = d["found"]
            has_path = d["has_path"]
            found_pct = 100.0 * found / injected if injected else 0.0
            has_path_pct = 100.0 * has_path / injected if injected else 0.0
            w.writerow([v, m, cls, kind, injected, found, f"{found_pct:.1f}", has_path, f"{has_path_pct:.1f}"])

    # Optional Markdown (simple)
    out_md = Path(args.out_md)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    lines = []
    lines.append("# Error types report (invalid cases only)")
    lines.append("")
    lines.append(f"Source: `{corr_path}`")
    lines.append("")
    lines.append("| validator | model | error_class | kind | injected | found | found, % | has_path | has_path, % |")
    lines.append("|---|---|---|---|---:|---:|---:|---:|---:|")
    for (v, m, cls, kind), d in sorted(stats.items()):
        injected = d["injected"]
        found = d["found"]
        has_path = d["has_path"]
        found_pct = 100.0 * found / injected if injected else 0.0
        has_path_pct = 100.0 * has_path / injected if injected else 0.0
        lines.append(f"| {v} | {m} | {cls} | {kind} | {injected} | {found} | {found_pct:.1f} | {has_path} | {has_path_pct:.1f} |")
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(f"Wrote: {out_csv}")
    print(f"Wrote: {out_md}")


if __name__ == "__main__":
    main()
