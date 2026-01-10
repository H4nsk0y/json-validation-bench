# Experimental comparison of JSON validation libraries in Python

## Description
This repository contains an experimental study of JSON validation libraries in Python.
The goal is to compare the tools in terms of correctness, performance, memory consumption, and scalability
on structured JSON-like data (after deserialization to Python dict/list).

The study was conducted within the course **Software Testing Methods** at Peter the Great St. Petersburg Polytechnic University.

## Authors and course
**Main author**  
Mirzoev Khanakhmed Begakhmedovich

**Advisor and minor author**  
Parkhomenko Vladimir Andreevich

Peter the Great St. Petersburg Polytechnic University  
Course: Software Testing Methods

## Validation libraries
The following Python libraries are compared:
- jsonschema
- pydantic
- marshmallow
- cerberus

All libraries implement the same validation rules to ensure a fair comparison.

## Data models
Three JSON data models are used:
- **User**: a flat object with typed fields and value constraints;
- **Tree**: a recursive hierarchical structure (depth scalability);
- **Graph**: a graph structure with node references and additional semantic constraints (referential integrity, uniqueness).

## Datasets
Two dataset modes are supported:

- **builtin**: 14 handcrafted test cases used as a **sanity-check** for quick verification of the validation rules
  and error classification. This dataset is **not used** to generate the synthetic dataset.
  The complete list of builtin cases (IDs, expected outcomes, and the corresponding generator/mutation function names)
  is documented in `docs/builtin_cases.md`.

- **synthetic**: automatically generated datasets with controlled size/structure and controlled error types.
  The synthetic dataset used for Table 1 in the theses contains **1800 cases**.
  Case families (error kinds/classes and the corresponding generator + mutation functions) are documented in
  `docs/synthetic_cases.md`.

Final result artifacts used in the theses are stored in:
- `src/results/builtin_final/`
- `src/results/synth_final/`

## Diagrams
Editable diagrams (draw.io) for the algorithm flow and architecture are stored in `diagrams/`.

## Installation
Create and activate a virtual environment, then install dependencies:

```bash
python -m venv .venv
# Windows (Git Bash):
source .venv/Scripts/activate
pip install -r requirements.txt
```

## Running the benchmark
All scripts are located in `src/`.

### Lightweight demo run (fast)
```bash
python src/experiment.py --dataset builtin --outdir src/results/example --repeat 1 --runs 1 --depths 1 --depth-repeat 1 --graph-sizes 10 --graph-repeat 1
```

### Reproduce the theses run (synthetic, 1800 cases)
This matches the dataset size stated in Table 1: 300 valid + 300 invalid per model, 3 models → 1800 cases.
```bash
python src/experiment.py --dataset synthetic --outdir src/results/synth_final --synthetic-valid 300 --synthetic-invalid 300 --seed 1
```

## Table 1 generation (DOCX)
Table 1 for the theses is generated automatically from CSV artifacts:
`perf_agg.csv`, `perf_by_model_agg.csv`, `correctness.csv`.

Requirements:
```bash
pip install python-docx
```

Generate Table 1 (synthetic results):
```bash
python src/make_table.py --results src/results/synth_final --out-docx docs/table1_synth_final.docx --out-csv docs/table1_synth_final.csv
```

## Error types report (injected vs found, invalid cases only)
This report summarizes how many injected invalid cases of each kind were found by validators,
and how often validators provide an error path (`has_path`).

```bash
python src/error_types_report.py --results src/results/synth_final
```

Tip (save output to a file):
```bash
python src/error_types_report.py --results src/results/synth_final > docs/error_types_report_synth.md
```

## Output files
Each run produces CSV/JSON artifacts in the selected output directory:
- correctness.csv
- correctness_summary.csv
- correctness_mismatches.csv
- perf_agg.csv
- perf_by_model_agg.csv
- tree_depth_agg.csv
- graph_size_agg.csv
- summary.json
