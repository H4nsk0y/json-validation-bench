# Error types report (invalid cases only)

Source: `src\results\synth_final\correctness.csv`

| validator | model | error_class | kind | injected | found | found, % | has_path | has_path, % |
|---|---|---|---|---:|---:|---:|---:|---:|
| cerberus | graph | broken_reference | broken_reference | 100 | 100 | 100.0 | 100 | 100.0 |
| cerberus | graph | duplicate_id | duplicate_node_id | 100 | 100 | 100.0 | 100 | 100.0 |
| cerberus | graph | missing_required | missing_nodes | 100 | 100 | 100.0 | 100 | 100.0 |
| cerberus | tree | deep_error | deep_id_not_str | 100 | 100 | 100.0 | 100 | 100.0 |
| cerberus | tree | missing_required | missing_children | 100 | 100 | 100.0 | 100 | 100.0 |
| cerberus | tree | wrong_type | children_not_list | 100 | 100 | 100.0 | 100 | 100.0 |
| cerberus | user | constraint_violation | invalid_theme | 60 | 60 | 100.0 | 60 | 100.0 |
| cerberus | user | extra_field | extra_field | 60 | 60 | 100.0 | 60 | 100.0 |
| cerberus | user | missing_required | missing_id | 60 | 60 | 100.0 | 60 | 100.0 |
| cerberus | user | missing_required | missing_sms | 60 | 60 | 100.0 | 60 | 100.0 |
| cerberus | user | wrong_type | age_as_string | 60 | 60 | 100.0 | 60 | 100.0 |
| jsonschema | graph | broken_reference | broken_reference | 100 | 100 | 100.0 | 100 | 100.0 |
| jsonschema | graph | duplicate_id | duplicate_node_id | 100 | 100 | 100.0 | 100 | 100.0 |
| jsonschema | graph | missing_required | missing_nodes | 100 | 100 | 100.0 | 0 | 0.0 |
| jsonschema | tree | deep_error | deep_id_not_str | 100 | 100 | 100.0 | 100 | 100.0 |
| jsonschema | tree | missing_required | missing_children | 100 | 100 | 100.0 | 0 | 0.0 |
| jsonschema | tree | wrong_type | children_not_list | 100 | 100 | 100.0 | 100 | 100.0 |
| jsonschema | user | constraint_violation | invalid_theme | 60 | 60 | 100.0 | 60 | 100.0 |
| jsonschema | user | extra_field | extra_field | 60 | 60 | 100.0 | 0 | 0.0 |
| jsonschema | user | missing_required | missing_id | 60 | 60 | 100.0 | 0 | 0.0 |
| jsonschema | user | missing_required | missing_sms | 60 | 60 | 100.0 | 60 | 100.0 |
| jsonschema | user | wrong_type | age_as_string | 60 | 60 | 100.0 | 60 | 100.0 |
| marshmallow | graph | broken_reference | broken_reference | 100 | 100 | 100.0 | 100 | 100.0 |
| marshmallow | graph | duplicate_id | duplicate_node_id | 100 | 100 | 100.0 | 100 | 100.0 |
| marshmallow | graph | missing_required | missing_nodes | 100 | 100 | 100.0 | 100 | 100.0 |
| marshmallow | tree | deep_error | deep_id_not_str | 100 | 100 | 100.0 | 100 | 100.0 |
| marshmallow | tree | missing_required | missing_children | 100 | 100 | 100.0 | 100 | 100.0 |
| marshmallow | tree | wrong_type | children_not_list | 100 | 100 | 100.0 | 100 | 100.0 |
| marshmallow | user | constraint_violation | invalid_theme | 60 | 60 | 100.0 | 60 | 100.0 |
| marshmallow | user | extra_field | extra_field | 60 | 60 | 100.0 | 60 | 100.0 |
| marshmallow | user | missing_required | missing_id | 60 | 60 | 100.0 | 60 | 100.0 |
| marshmallow | user | missing_required | missing_sms | 60 | 60 | 100.0 | 60 | 100.0 |
| marshmallow | user | wrong_type | age_as_string | 60 | 60 | 100.0 | 60 | 100.0 |
| pydantic | graph | broken_reference | broken_reference | 100 | 100 | 100.0 | 100 | 100.0 |
| pydantic | graph | duplicate_id | duplicate_node_id | 100 | 100 | 100.0 | 100 | 100.0 |
| pydantic | graph | missing_required | missing_nodes | 100 | 100 | 100.0 | 100 | 100.0 |
| pydantic | tree | deep_error | deep_id_not_str | 100 | 100 | 100.0 | 100 | 100.0 |
| pydantic | tree | missing_required | missing_children | 100 | 100 | 100.0 | 100 | 100.0 |
| pydantic | tree | wrong_type | children_not_list | 100 | 100 | 100.0 | 100 | 100.0 |
| pydantic | user | constraint_violation | invalid_theme | 60 | 60 | 100.0 | 60 | 100.0 |
| pydantic | user | extra_field | extra_field | 60 | 60 | 100.0 | 60 | 100.0 |
| pydantic | user | missing_required | missing_id | 60 | 60 | 100.0 | 60 | 100.0 |
| pydantic | user | missing_required | missing_sms | 60 | 60 | 100.0 | 60 | 100.0 |
| pydantic | user | wrong_type | age_as_string | 60 | 60 | 100.0 | 60 | 100.0 |
