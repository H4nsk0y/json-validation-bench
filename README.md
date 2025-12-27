# Experimental comparison of JSON validation libraries in Python

## Description
This repository contains an experimental study of JSON validation libraries in Python.
The goal of the work is to compare different validation tools in terms of correctness,
performance, memory consumption, and scalability.

The experiment was conducted within the course
"Software Testing Methods" and focuses on validation of structured JSON data
using a unified set of validation rules.

## Validation libraries
The following Python libraries are compared in the experiment:
- jsonschema
- pydantic
- marshmallow
- cerberus

All libraries implement the same validation rules to ensure a fair and comparable evaluation.

## Data models
Three JSON data models are used:
- **User** — a flat object with typed fields and value constraints;
- **Tree** — a recursive hierarchical structure;
- **Graph** — a graph structure with node references and additional semantic constraints.

## Datasets
Two dataset modes are supported:

- **builtin** — 14 handcrafted test cases designed to cover typical validation errors
  such as missing required fields, wrong data types, extra fields, deep structural errors,
  and broken references;
- **synthetic** — automatically generated datasets with controlled size, structure,
  and error types.

Synthetic datasets are reproducible using a fixed random seed.

## Algorithm
The experimental procedure consists of the following stages:
1. Validation correctness check on all test cases;
2. Performance and memory benchmarking;
3. Scalability analysis for trees with increasing depth;
4. Scalability analysis for graphs with increasing size.

The algorithm flow and project architecture are provided as editable diagrams
in the `diagrams/` directory.

## Installation
Create and activate a virtual environment, then install the required dependencies:

```bash
python -m venv .venv
source .venv/Scripts/activate
pip install -r requirements.txt
```

## Running the benchmark

### Lightweight demo run
A minimal run for demonstration and quick verification:

```bash
python experiment.py \
  --dataset builtin \
  --outdir results/example \
  --repeat 1 \
  --runs 1 \
  --depths 1 \
  --depth-repeat 1 \
  --graph-sizes 10 \
  --graph-repeat 1
```

### Full experiment with synthetic dataset
```bash
python experiment.py --dataset synthetic
```

## Output
The experiment produces result files in CSV and JSON formats:
- correctness.csv
- correctness_summary.csv
- correctness_mismatches.csv
- perf_agg.csv
- perf_by_model_agg.csv
- tree_depth_agg.csv
- graph_size_agg.csv
- summary.json

All result files are saved in the specified output directory.

## Repository structure
```
json-validation-bench/
├─ experiment.py        # experiment orchestration
├─ generators.py        # test case generation (builtin and synthetic)
├─ models.py            # validation rules and validator implementations
├─ metrics.py           # performance, memory, and error metrics
├─ results_io.py        # result serialization to CSV and JSON
├─ requirements.txt     # project dependencies
├─ diagrams/            # algorithm and architecture diagrams (draw.io)
└─ results/             # example output data
```

## Author
Mirzoev Khanakhmed Begakhmedovich  
Peter the Great St. Petersburg Polytechnic University  
Course: Software Testing Methods
