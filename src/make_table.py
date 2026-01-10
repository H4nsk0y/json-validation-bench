#!/usr/bin/env python3
"""
Generate Table 1 for the conference theses from benchmark CSV artifacts.

Outputs:
- DOCX table with grouped rows (validator spans 4 rows: user/tree/graph/sum)
- Optionally also outputs a CSV copy (easy to inspect)

Requires: python-docx (pip install python-docx)

Usage:
  python src/make_table.py --results src/results/synth_final --out-docx docs/table1.docx
  python src/make_table.py --results src/results/builtin_final --out-docx docs/table1.docx
"""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from typing import Dict, Tuple, List

try:
    from docx import Document
    from docx.shared import Cm, Pt
    from docx.oxml.ns import qn
except ImportError as e:
    raise SystemExit("python-docx is required: pip install python-docx") from e

MODELS = ("user", "tree", "graph")
STRUCTURES = ("user", "tree", "graph", "sum")  # sum = overall (subset=all)
VALIDATORS = ("jsonschema", "pydantic", "marshmallow", "cerberus")


def read_csv(path: Path) -> List[dict]:
    with path.open("r", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def fmt_int(x: float) -> str:
    return f"{x:.0f}"


def fmt_pct(x: float) -> str:
    return f"{x:.0f}"


def fmt_mem(rss_delta: float, tracemalloc_peak: float) -> str:
    # Memory column format: ΔRSS / tracemalloc (MiB)
    return f"{rss_delta:.3f} / {tracemalloc_peak:.3f}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", type=str, required=True, help="Results directory (e.g., src/results/synth_final)")
    ap.add_argument("--out-docx", type=str, default="docs/table1.docx", help="Output DOCX path")
    ap.add_argument("--out-csv", type=str, default="", help="Optional CSV output path (same layout without merges)")
    args = ap.parse_args()

    results_dir = Path(args.results)
    perf_agg_path = results_dir / "perf_agg.csv"
    perf_by_model_path = results_dir / "perf_by_model_agg.csv"
    correctness_path = results_dir / "correctness.csv"

    missing = [p for p in (perf_agg_path, perf_by_model_path, correctness_path) if not p.exists()]
    if missing:
        raise SystemExit(f"Missing required files in {results_dir}: " + ", ".join(p.name for p in missing))

    perf_agg = read_csv(perf_agg_path)
    perf_by_model = read_csv(perf_by_model_path)
    correctness = read_csv(correctness_path)

    # Overall metrics (subset=all)
    overall: Dict[str, dict] = {}
    for row in perf_agg:
        if row.get("subset") != "all":
            continue
        v = row["validator"]
        overall[v] = {
            "thr": float(row["validations_per_s_median"]),
            "tm": float(row["tracemalloc_peak_mib_median"]),
            "rss": float(row["rss_peak_delta_mib_median"]),
        }

    # Per-model metrics (subset=all)
    by_model: Dict[Tuple[str, str], dict] = {}
    for row in perf_by_model:
        if row.get("subset") != "all":
            continue
        v = row["validator"]
        m = row["model"]
        by_model[(v, m)] = {
            "thr": float(row["validations_per_s_median"]),
            "tm": float(row["tracemalloc_peak_mib_median"]),
            "rss": float(row["rss_peak_delta_mib_median"]),
        }

    # has_path% among invalid cases (expected==0)
    hp_counts: Dict[Tuple[str, str], Tuple[int, int]] = {}
    hp_counts_all: Dict[str, Tuple[int, int]] = {}
    for row in correctness:
        try:
            expected = int(row.get("expected", "0"))
        except ValueError:
            continue
        if expected != 0:
            continue

        v = row["validator"]
        m = row["model"]
        has_path = int(row.get("has_path", "0"))

        wp, tot = hp_counts.get((v, m), (0, 0))
        hp_counts[(v, m)] = (wp + has_path, tot + 1)

        wp2, tot2 = hp_counts_all.get(v, (0, 0))
        hp_counts_all[v] = (wp2 + has_path, tot2 + 1)

    hp_pct: Dict[Tuple[str, str], float] = {}
    hp_pct_all: Dict[str, float] = {}
    for (v, m), (wp, tot) in hp_counts.items():
        hp_pct[(v, m)] = 100.0 * wp / tot if tot else 0.0
    for v, (wp, tot) in hp_counts_all.items():
        hp_pct_all[v] = 100.0 * wp / tot if tot else 0.0

    # Optional CSV output (without merges)
    if args.out_csv:
        out_csv = Path(args.out_csv)
        out_csv.parent.mkdir(parents=True, exist_ok=True)
        with out_csv.open("w", encoding="utf-8", newline="") as f:
            w = csv.writer(f)
            w.writerow(["validator", "structure", "validations_per_s_median", "has_path_pct", "memory_dRSS_tracemalloc_mib"])
            for v in VALIDATORS:
                for s in STRUCTURES:
                    if s == "sum":
                        thr = overall[v]["thr"]
                        hp = hp_pct_all.get(v, 0.0)
                        mem = fmt_mem(overall[v]["rss"], overall[v]["tm"])
                    else:
                        thr = by_model[(v, s)]["thr"]
                        hp = hp_pct.get((v, s), 0.0)
                        mem = fmt_mem(by_model[(v, s)]["rss"], by_model[(v, s)]["tm"])
                    w.writerow([v, s, fmt_int(thr), fmt_pct(hp), mem])

    # DOCX output
    out_docx = Path(args.out_docx)
    out_docx.parent.mkdir(parents=True, exist_ok=True)

    doc = Document()
    # default font
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(12)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

    doc.add_paragraph("Таблица 1 - Сводные результаты эксперимента (user/tree/graph и sum).")
    doc.add_paragraph('Примечание: "Относительное потребление памяти" = ΔRSS / tracemalloc peak (MiB), медиана.')

    rows = 1 + len(VALIDATORS) * len(STRUCTURES)
    cols = 5
    table = doc.add_table(rows=rows, cols=cols)
    table.style = "Table Grid"

    col_widths = [Cm(3.0), Cm(2.2), Cm(5.0), Cm(4.0), Cm(5.0)]
    for i, w in enumerate(col_widths):
        for r in table.rows:
            r.cells[i].width = w

    hdr = table.rows[0].cells
    hdr[0].text = "Валидатор"
    hdr[1].text = "Структуры"
    hdr[2].text = "Пропускная способность, валид./с (медиана)"
    hdr[3].text = "Доля сообщений с путем к ошибке, %"
    hdr[4].text = "Относительное потребление памяти (ΔRSS / tracemalloc), MiB"

    row_idx = 1
    for v in VALIDATORS:
        start_row = row_idx
        for s in STRUCTURES:
            cells = table.rows[row_idx].cells
            cells[0].text = v  # merged after filling
            cells[1].text = s

            if s == "sum":
                thr = overall[v]["thr"]
                hp = hp_pct_all.get(v, 0.0)
                mem = fmt_mem(overall[v]["rss"], overall[v]["tm"])
            else:
                thr = by_model[(v, s)]["thr"]
                hp = hp_pct.get((v, s), 0.0)
                mem = fmt_mem(by_model[(v, s)]["rss"], by_model[(v, s)]["tm"])

            cells[2].text = fmt_int(thr)
            cells[3].text = fmt_pct(hp)
            cells[4].text = mem
            row_idx += 1

        # merge validator column across 4 rows
        table.cell(start_row, 0).merge(table.cell(start_row + len(STRUCTURES) - 1, 0))

    doc.save(out_docx)


if __name__ == "__main__":
    main()
