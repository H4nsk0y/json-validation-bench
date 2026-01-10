# Builtin dataset (14 handcrafted cases)

The **builtin** dataset is a compact set of handcrafted cases used as a **sanity-check**:
it validates that (1) the validation rules are implemented consistently across all validators and
(2) violations are mapped to the intended error classes.

Source of builtin cases: `get_builtin_test_cases()` in `src/generators.py` (cases are defined as inline dictionaries).

## How to interpret function names below
- **Builtin source**: all builtin cases are defined inside `get_builtin_test_cases()` (inline dicts).
- **Synthetic analog**: the corresponding generator/mutation function used in the synthetic dataset builder.

| Case name (ID) | Model | Expected | Error class | Builtin source | Synthetic analog (function / kind) | What we check | Expected outcome |
|---|---|---|---|---|---|---|---|
| valid_full | user | valid | valid | get_builtin_test_cases | generate_user(seed, with_age=True/None) | Fully valid user object with required fields, types, nested notifications | Valid |
| valid_without_age | user | valid | valid | get_builtin_test_cases | generate_user(seed, with_age=False) | `age` is optional (field can be absent) | Valid |
| missing_id | user | invalid | missing_required | get_builtin_test_cases | mutate_user_make_invalid(kind="missing_id") | Missing required field `id` | Invalid (missing required field) |
| age_as_string | user | invalid | wrong_type | get_builtin_test_cases | mutate_user_make_invalid(kind="age_as_string") | Wrong type: `age` is string instead of integer | Invalid (type mismatch) |
| extra_field | user | invalid | extra_field | get_builtin_test_cases | mutate_user_make_invalid(kind="extra_field") | Extra field is present while extra fields are forbidden | Invalid (extra field) |
| invalid_theme | user | invalid | constraint_violation | get_builtin_test_cases | mutate_user_make_invalid(kind="invalid_theme") | Enum constraint: `settings.theme` must be "light" or "dark" | Invalid (constraint violation) |
| tree_valid | tree | valid | valid | get_builtin_test_cases | generate_tree(depth, branching) | Valid recursive tree structure | Valid |
| tree_missing_children | tree | invalid | missing_required | get_builtin_test_cases | mutate_tree_make_invalid(kind="missing_children") | Missing required field `children` in tree node | Invalid (missing required field) |
| tree_children_not_list | tree | invalid | wrong_type | get_builtin_test_cases | mutate_tree_make_invalid(kind="children_not_list") | Wrong type: `children` is not a list | Invalid (type mismatch) |
| tree_deep_invalid | tree | invalid | deep_error | get_builtin_test_cases | mutate_tree_make_invalid(kind="deep_id_not_str") | Deep nested violation: child node `id` is not a string | Invalid (nested / deep violation) |
| graph_valid | graph | valid | valid | get_builtin_test_cases | generate_graph(n_nodes, n_edges, seed) | Valid graph with consistent node/edge references | Valid |
| graph_missing_nodes | graph | invalid | missing_required | get_builtin_test_cases | mutate_graph_make_invalid(kind="missing_nodes") | Missing required field `nodes` in graph | Invalid (missing required field) |
| graph_duplicate_node_id | graph | invalid | duplicate_id | get_builtin_test_cases | mutate_graph_make_invalid(kind="duplicate_node_id") | Semantic constraint: node ids must be unique | Invalid (duplicate id) |
| graph_edge_to_missing_node | graph | invalid | broken_reference | get_builtin_test_cases | mutate_graph_make_invalid(kind="broken_reference") | Referential integrity: edge references a non-existent node | Invalid (broken reference) |
