# experiment.py
from __future__ import annotations

import argparse
import statistics
from pathlib import Path
from typing import Any, Dict, List, Tuple

from generators import (
    get_builtin_test_cases,
    generate_tree,
    generate_graph,
    build_synthetic_cases,
)
from models import VALIDATORS
from metrics import measure_time_tracemalloc_rss_peak, error_quality
from results_io import write_csv, write_json


def _median(xs: List[float]) -> float:
    return float(statistics.median(xs)) if xs else 0.0


def _bytes_to_mib(b: float) -> float:
    return b / 1024 / 1024


def _validate_once(vfn, case: Dict[str, Any]) -> Tuple[bool, str, Dict[str, Any]]:
    return vfn(case["data"], case["model"])


def _measure_many(run_fn, runs: int) -> Tuple[List[float], List[float], List[float], List[float]]:
    times: List[float] = []
    tm_peaks: List[float] = []
    rss_befores: List[float] = []
    rss_peaks: List[float] = []

    for _ in range(runs):
        duration, tm_peak_b, rss_before_b, rss_peak_b = measure_time_tracemalloc_rss_peak(run_fn)
        times.append(duration)
        tm_peaks.append(_bytes_to_mib(tm_peak_b))
        rss_befores.append(_bytes_to_mib(rss_before_b))
        rss_peaks.append(_bytes_to_mib(rss_peak_b))

    return times, tm_peaks, rss_befores, rss_peaks


def _make_perf_rows(
    tag: str,
    cases: List[Dict[str, Any]],
    repeat: int,
    runs: int,
    extra_cols: Dict[str, Any] | None = None,
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    extra_cols = extra_cols or {}

    agg_rows: List[Dict[str, Any]] = []
    raw_rows: List[Dict[str, Any]] = []

    total_validations = repeat * len(cases)

    for vname, vfn in VALIDATORS.items():

        def _run():
            for _ in range(repeat):
                for c in cases:
                    _validate_once(vfn, c)

        times, tm_peaks, rss_befores, rss_peaks = _measure_many(_run, runs=runs)
        deltas = [rp - rb for rb, rp in zip(rss_befores, rss_peaks)]

        for i in range(runs):
            raw_rows.append(
                {
                    **extra_cols,
                    "subset": tag,
                    "validator": vname,
                    "run": i + 1,
                    "validations": total_validations,
                    "time_s": round(times[i], 6),
                    "validations_per_s": round((total_validations / times[i]) if times[i] > 0 else 0.0, 2),
                    "tracemalloc_peak_mib": round(tm_peaks[i], 6),
                    "rss_before_mib": round(rss_befores[i], 6),
                    "rss_peak_mib": round(rss_peaks[i], 6),
                    "rss_peak_delta_mib": round(deltas[i], 6),
                }
            )

        t_med = _median(times)
        tm_med = _median(tm_peaks)
        rb_med = _median(rss_befores)
        rp_med = _median(rss_peaks)
        d_med = _median(deltas)

        agg_rows.append(
            {
                **extra_cols,
                "subset": tag,
                "validator": vname,
                "runs": runs,
                "validations": total_validations,
                "time_s_median": round(t_med, 6),
                "validations_per_s_median": round((total_validations / t_med) if t_med > 0 else 0.0, 2),
                "tracemalloc_peak_mib_median": round(tm_med, 6),
                "rss_before_mib_median": round(rb_med, 6),
                "rss_peak_mib_median": round(rp_med, 6),
                "rss_peak_delta_mib_median": round(d_med, 6),
            }
        )

    return agg_rows, raw_rows


def summarize_correctness_rows(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    buckets: Dict[tuple, Dict[str, int]] = {}

    for r in rows:
        key = (r.get("validator", ""), r.get("model", ""))
        if key not in buckets:
            buckets[key] = {"total": 0, "matches": 0}
        buckets[key]["total"] += 1
        buckets[key]["matches"] += int(r.get("match", 0))

    out: List[Dict[str, Any]] = []
    for (validator, model), v in sorted(buckets.items()):
        total = v["total"]
        matches = v["matches"]
        rate = (matches / total * 100.0) if total else 0.0
        out.append(
            {
                "validator": validator,
                "model": model,
                "total": total,
                "matches": matches,
                "match_rate_percent": round(rate, 2),
            }
        )
    return out


def run_correctness(cases: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for vname, vfn in VALIDATORS.items():
        for c in cases:
            ok, err_text, err_info = _validate_once(vfn, c)
            expected = bool(c["expected_valid"])
            match = int(ok == expected)

            q = {"message_len": 0, "has_path": 0}
            if not ok:
                q = error_quality(err_text, err_info)

            rows.append(
                {
                    "validator": vname,
                    "case": c.get("name", ""),
                    "model": c.get("model", ""),
                    "error_class": c.get("error_class", ""),
                    "expected": int(expected),
                    "got": int(ok),
                    "match": match,
                    "message_len": q["message_len"],
                    "has_path": q["has_path"],
                }
            )
    return rows


def run_perf_all_valid_invalid(cases: List[Dict[str, Any]], repeat: int, runs: int):
    valid_cases = [c for c in cases if bool(c.get("expected_valid")) is True]
    invalid_cases = [c for c in cases if bool(c.get("expected_valid")) is False]

    agg_all, raw_all = _make_perf_rows("all", cases, repeat=repeat, runs=runs)
    agg_valid, raw_valid = ([], [])
    agg_invalid, raw_invalid = ([], [])

    if valid_cases:
        agg_valid, raw_valid = _make_perf_rows("valid", valid_cases, repeat=repeat, runs=runs)
    if invalid_cases:
        agg_invalid, raw_invalid = _make_perf_rows("invalid", invalid_cases, repeat=repeat, runs=runs)

    return (agg_all + agg_valid + agg_invalid), (raw_all + raw_valid + raw_invalid)


def run_perf_by_model(cases: List[Dict[str, Any]], repeat: int, runs: int):
    models = ["user", "tree", "graph"]
    agg_rows: List[Dict[str, Any]] = []
    raw_rows: List[Dict[str, Any]] = []

    for m in models:
        m_cases = [c for c in cases if c.get("model") == m]
        if not m_cases:
            continue

        agg, raw = _make_perf_rows("all", m_cases, repeat=repeat, runs=runs, extra_cols={"model": m})
        agg_rows += agg
        raw_rows += raw

        v_cases = [c for c in m_cases if bool(c.get("expected_valid")) is True]
        if v_cases:
            agg, raw = _make_perf_rows("valid", v_cases, repeat=repeat, runs=runs, extra_cols={"model": m})
            agg_rows += agg
            raw_rows += raw

        iv_cases = [c for c in m_cases if bool(c.get("expected_valid")) is False]
        if iv_cases:
            agg, raw = _make_perf_rows("invalid", iv_cases, repeat=repeat, runs=runs, extra_cols={"model": m})
            agg_rows += agg
            raw_rows += raw

    return agg_rows, raw_rows


def run_tree_depth(depths: List[int], branching: int, repeat: int, runs: int):
    agg_rows: List[Dict[str, Any]] = []
    raw_rows: List[Dict[str, Any]] = []

    for depth in depths:
        tree = generate_tree(depth=depth, branching=branching)
        cases = [{"name": "tree_generated", "model": "tree", "data": tree, "expected_valid": True, "error_class": "valid"}]

        agg, raw = _make_perf_rows(
            tag="valid",
            cases=cases,
            repeat=repeat,
            runs=runs,
            extra_cols={"depth": depth, "branching": branching},
        )
        agg_rows += agg
        raw_rows += raw

    return agg_rows, raw_rows


def run_graph_size(
    sizes: List[int],
    edge_factor: int,
    repeat: int,
    runs: int,
):
    agg_rows: List[Dict[str, Any]] = []
    raw_rows: List[Dict[str, Any]] = []

    for n in sizes:
        n_edges = max(0, n * edge_factor)

        g_valid = generate_graph(n_nodes=n, n_edges=n_edges, seed=123 + n)
        g_invalid = {
            "nodes": g_valid["nodes"],
            "edges": (g_valid["edges"][: max(0, len(g_valid["edges"]) - 1)] + [{"from": "n0", "to": "n_missing"}]),
        }

        cases_valid = [{"name": "graph_generated_valid", "model": "graph", "data": g_valid, "expected_valid": True, "error_class": "valid"}]
        agg, raw = _make_perf_rows(
            tag="valid",
            cases=cases_valid,
            repeat=repeat,
            runs=runs,
            extra_cols={"graph_nodes": n, "graph_edges": n_edges, "scenario": "valid"},
        )
        agg_rows += agg
        raw_rows += raw

        cases_invalid = [{"name": "graph_generated_invalid", "model": "graph", "data": g_invalid, "expected_valid": False, "error_class": "broken_reference"}]
        agg, raw = _make_perf_rows(
            tag="invalid",
            cases=cases_invalid,
            repeat=repeat,
            runs=runs,
            extra_cols={"graph_nodes": n, "graph_edges": n_edges, "scenario": "broken_reference"},
        )
        agg_rows += agg
        raw_rows += raw

    return agg_rows, raw_rows


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()

    p.add_argument("--dataset", type=str, default="builtin", choices=["builtin", "synthetic"])
    p.add_argument("--outdir", type=str, default="results")

    p.add_argument("--repeat", type=int, default=500)
    p.add_argument("--runs", type=int, default=5)

    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--synthetic-valid", type=int, default=500)
    p.add_argument("--synthetic-invalid", type=int, default=500)

    p.add_argument("--synthetic-tree-depth", type=int, default=5)
    p.add_argument("--synthetic-tree-branching", type=int, default=2)
    p.add_argument("--synthetic-graph-nodes", type=int, default=50)
    p.add_argument("--synthetic-graph-edge-factor", type=int, default=2)

    p.add_argument("--depths", type=str, default="1,3,5,7")
    p.add_argument("--branching", type=int, default=2)
    p.add_argument("--depth-repeat", type=int, default=200)

    p.add_argument("--graph-sizes", type=str, default="10,50,100,200")
    p.add_argument("--graph-edge-factor", type=int, default=2)
    p.add_argument("--graph-repeat", type=int, default=200)

    return p.parse_args()


def main() -> None:
    args = parse_args()
    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)

    if args.dataset == "builtin":
        cases = get_builtin_test_cases()
        dataset_mode = "builtin"
        print(f"Using built-in cases: {len(cases)}")
    else:
        cases = build_synthetic_cases(
            n_valid_per_model=args.synthetic_valid,
            n_invalid_per_model=args.synthetic_invalid,
            seed=args.seed,
            tree_depth=args.synthetic_tree_depth,
            tree_branching=args.synthetic_tree_branching,
            graph_nodes=args.synthetic_graph_nodes,
            graph_edge_factor=args.synthetic_graph_edge_factor,
        )
        dataset_mode = "synthetic"
        print(f"Using synthetic cases: {len(cases)}")

    correctness_rows = run_correctness(cases)
    write_csv(
        outdir / "correctness.csv",
        correctness_rows,
        fieldnames=["validator", "case", "model", "error_class", "expected", "got", "match", "message_len", "has_path"],
    )

    correctness_summary_rows = summarize_correctness_rows(correctness_rows)
    write_csv(
        outdir / "correctness_summary.csv",
        correctness_summary_rows,
        fieldnames=["validator", "model", "total", "matches", "match_rate_percent"],
    )

    mismatches = [r for r in correctness_rows if int(r.get("match", 0)) == 0]
    write_csv(
        outdir / "correctness_mismatches.csv",
        mismatches,
        fieldnames=["validator", "case", "model", "error_class", "expected", "got", "match", "message_len", "has_path"],
    )

    perf_agg, perf_raw = run_perf_all_valid_invalid(cases, repeat=args.repeat, runs=args.runs)
    write_csv(
        outdir / "perf_agg.csv",
        perf_agg,
        fieldnames=[
            "subset", "validator", "runs", "validations",
            "time_s_median", "validations_per_s_median",
            "tracemalloc_peak_mib_median",
            "rss_before_mib_median", "rss_peak_mib_median", "rss_peak_delta_mib_median",
        ],
    )
    write_csv(
        outdir / "perf_runs.csv",
        perf_raw,
        fieldnames=[
            "subset", "validator", "run", "validations",
            "time_s", "validations_per_s",
            "tracemalloc_peak_mib",
            "rss_before_mib", "rss_peak_mib", "rss_peak_delta_mib",
        ],
    )

    pbm_agg, pbm_raw = run_perf_by_model(cases, repeat=args.repeat, runs=args.runs)
    write_csv(
        outdir / "perf_by_model_agg.csv",
        pbm_agg,
        fieldnames=[
            "model", "subset", "validator", "runs", "validations",
            "time_s_median", "validations_per_s_median",
            "tracemalloc_peak_mib_median",
            "rss_before_mib_median", "rss_peak_mib_median", "rss_peak_delta_mib_median",
        ],
    )
    write_csv(
        outdir / "perf_by_model_runs.csv",
        pbm_raw,
        fieldnames=[
            "model", "subset", "validator", "run", "validations",
            "time_s", "validations_per_s",
            "tracemalloc_peak_mib",
            "rss_before_mib", "rss_peak_mib", "rss_peak_delta_mib",
        ],
    )

    depths = [int(x.strip()) for x in args.depths.split(",") if x.strip()]
    td_agg, td_raw = run_tree_depth(
        depths=depths,
        branching=args.branching,
        repeat=args.depth_repeat,
        runs=args.runs,
    )
    write_csv(
        outdir / "tree_depth_agg.csv",
        td_agg,
        fieldnames=[
            "depth", "branching", "subset", "validator", "runs", "validations",
            "time_s_median", "validations_per_s_median",
            "tracemalloc_peak_mib_median",
            "rss_before_mib_median", "rss_peak_mib_median", "rss_peak_delta_mib_median",
        ],
    )
    write_csv(
        outdir / "tree_depth_runs.csv",
        td_raw,
        fieldnames=[
            "depth", "branching", "subset", "validator", "run", "validations",
            "time_s", "validations_per_s",
            "tracemalloc_peak_mib",
            "rss_before_mib", "rss_peak_mib", "rss_peak_delta_mib",
        ],
    )

    sizes = [int(x.strip()) for x in args.graph_sizes.split(",") if x.strip()]
    gs_agg, gs_raw = run_graph_size(
        sizes=sizes,
        edge_factor=args.graph_edge_factor,
        repeat=args.graph_repeat,
        runs=args.runs,
    )
    write_csv(
        outdir / "graph_size_agg.csv",
        gs_agg,
        fieldnames=[
            "graph_nodes", "graph_edges", "scenario", "subset", "validator", "runs", "validations",
            "time_s_median", "validations_per_s_median",
            "tracemalloc_peak_mib_median",
            "rss_before_mib_median", "rss_peak_mib_median", "rss_peak_delta_mib_median",
        ],
    )
    write_csv(
        outdir / "graph_size_runs.csv",
        gs_raw,
        fieldnames=[
            "graph_nodes", "graph_edges", "scenario", "subset", "validator", "run", "validations",
            "time_s", "validations_per_s",
            "tracemalloc_peak_mib",
            "rss_before_mib", "rss_peak_mib", "rss_peak_delta_mib",
        ],
    )

    summary = {
        "dataset_mode": dataset_mode,
        "cases": len(cases),
        "repeat": args.repeat,
        "runs": args.runs,
        "depths": depths,
        "branching": args.branching,
        "depth_repeat": args.depth_repeat,
        "graph_sizes": sizes,
        "graph_edge_factor": args.graph_edge_factor,
        "graph_repeat": args.graph_repeat,
        "synthetic": {
            "seed": args.seed,
            "valid_per_model": args.synthetic_valid,
            "invalid_per_model": args.synthetic_invalid,
            "tree_depth": args.synthetic_tree_depth,
            "tree_branching": args.synthetic_tree_branching,
            "graph_nodes": args.synthetic_graph_nodes,
            "graph_edge_factor": args.synthetic_graph_edge_factor,
        } if dataset_mode == "synthetic" else None,
        "validators": list(VALIDATORS.keys()),
        "outputs": {
            "correctness_csv": str(outdir / "correctness.csv"),
            "correctness_summary_csv": str(outdir / "correctness_summary.csv"),
            "correctness_mismatches_csv": str(outdir / "correctness_mismatches.csv"),
            "perf_agg_csv": str(outdir / "perf_agg.csv"),
            "perf_runs_csv": str(outdir / "perf_runs.csv"),
            "perf_by_model_agg_csv": str(outdir / "perf_by_model_agg.csv"),
            "perf_by_model_runs_csv": str(outdir / "perf_by_model_runs.csv"),
            "tree_depth_agg_csv": str(outdir / "tree_depth_agg.csv"),
            "tree_depth_runs_csv": str(outdir / "tree_depth_runs.csv"),
            "graph_size_agg_csv": str(outdir / "graph_size_agg.csv"),
            "graph_size_runs_csv": str(outdir / "graph_size_runs.csv"),
        },
    }
    write_json(outdir / "summary.json", summary)

    print("Done. Results saved to:", outdir)


if __name__ == "__main__":
    main()
