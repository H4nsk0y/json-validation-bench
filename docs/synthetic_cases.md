# Synthetic dataset (generated cases)

The **synthetic** dataset is generated automatically by `build_synthetic_cases()` in `src/generators.py`.
It is used to obtain scalable and reproducible measurements of correctness, throughput and memory
under controlled model parameters.

## Generator parameters
Synthetic generation parameters are defined in `src/experiment.py` and passed to `build_synthetic_cases()`:
- `--synthetic-valid` – number of **valid** cases per model
- `--synthetic-invalid` – number of **invalid** cases per model
- `--seed` – random seed (reproducibility)
- tree parameters: `--synthetic-tree-depth`, `--synthetic-tree-branching`
- graph parameters: `--synthetic-graph-nodes`, `--synthetic-graph-edge-factor`

Total number of generated cases is:
`(synthetic_valid + synthetic_invalid) × 3`, where 3 is the number of models (user/tree/graph).

### Theses run (Table 1)
For Table 1 in the conference theses the following settings were used:
- `--synthetic-valid 300`
- `--synthetic-invalid 300`
- models: user/tree/graph

Total size: `(300 + 300) × 3 = 1800 cases`.

## Case naming scheme
Cases are created with stable names:
- `user_valid_<i>` (valid user cases)
- `user_invalid_<kind>_<i>` (invalid user cases)
- `tree_valid_<i>`, `tree_invalid_<kind>_<i>`
- `graph_valid_<i>`, `graph_invalid_<kind>_<i>`

## Case families (what we check and what we expect)

### User model
Valid cases are produced by:
- `generate_user(seed=..., with_age=True/False/None)`

Invalid cases are produced as: `mutate_user_make_invalid(base, kind=...)` with the following kinds:

| Kind | Error class | What we check | Expected outcome |
|---|---|---|---|
| `missing_id` | `missing_required` | Missing required field `id` | Invalid |
| `age_as_string` | `wrong_type` | Wrong type: `age` is string instead of integer | Invalid |
| `extra_field` | `extra_field` | Extra field when extras are forbidden | Invalid |
| `invalid_theme` | `constraint_violation` | Enum constraint: `settings.theme` must be `"light"` or `"dark"` | Invalid |
| `missing_sms` | `missing_required` | Missing required nested field `settings.notifications.sms` | Invalid |

### Tree model
Valid cases are produced by:
- `generate_tree(depth=..., branching=...)`

Invalid cases are produced as: `mutate_tree_make_invalid(base, kind=...)`:

| Kind | Error class | What we check | Expected outcome |
|---|---|---|---|
| `missing_children` | `missing_required` | Missing required field `children` | Invalid |
| `children_not_list` | `wrong_type` | Wrong type: `children` is not a list | Invalid |
| `deep_id_not_str` | `deep_error` | Deep nested violation: a child node `id` is not a string | Invalid |

### Graph model
Valid cases are produced by:
- `generate_graph(n_nodes=..., n_edges=..., seed=...)`

Invalid cases are produced as: `mutate_graph_make_invalid(base, kind=...)`:

| Kind | Error class | What we check | Expected outcome |
|---|---|---|---|
| `missing_nodes` | `missing_required` | Missing required field `nodes` | Invalid |
| `duplicate_node_id` | `duplicate_id` | Semantic constraint: node ids must be unique | Invalid |
| `broken_reference` | `broken_reference` | Referential integrity: edge references a non-existent node | Invalid |

## Distribution of invalid kinds
Invalid kinds are selected in a round-robin manner (`kind = kinds[i % len(kinds)]`),
so each kind appears approximately `N_invalid / K` times per model.
