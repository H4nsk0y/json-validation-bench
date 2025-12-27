"""
generators.py

Зачем нужен файл:
- встроенные демонстрационные кейсы (14 штук)
- генераторы синтетических структур:
  - generate_tree(depth, branching)
  - generate_graph(n_nodes, n_edges, seed)
- генерация синтетического набора кейсов (много разных объектов + контролируемые ошибки)

Идея synthetic:
- мы генерируем данные под те же правила, что и в валидаторах 
- невалидные кейсы получаем через простые мутации 
"""

from __future__ import annotations

import copy
import random
from typing import Any, Dict, List, Optional


# =========================================================
# Built-in demo cases (14)
# =========================================================

def get_builtin_test_cases() -> List[Dict[str, Any]]:
    """
    Встроенные кейсы для 3 моделей:
    - user (плоская)
    - tree (рекурсивная)
    - graph (ссылки между объектами)

    Возвращаем 14 кейсов:
    user: 6
    tree: 4
    graph: 4
    """
    cases: List[Dict[str, Any]] = []

    # ---------------- USER ----------------
    # Валидный пользователь
    valid_user = {
        "id": 123,
        "name": "Alice",
        "email": "alice@example.com",
        "age": 30,
        "roles": ["admin", "user"],
        "settings": {
            "theme": "dark",
            "notifications": {"email": True, "sms": False},
        },
    }

    cases += [
        {
            "name": "valid_full",
            "model": "user",
            "data": valid_user,
            "expected_valid": True,
            "error_class": "valid",
        },
        {
            "name": "valid_without_age", # age опционален 
            "model": "user",
            "data": {k: v for k, v in valid_user.items() if k != "age"},
            "expected_valid": True,
            "error_class": "valid",
        },
        {
            "name": "missing_id", # id обязателен
            "model": "user",
            "data": {k: v for k, v in valid_user.items() if k != "id"},  # удаляем id
            "expected_valid": False,
            "error_class": "missing_required",
        },
        {
            "name": "age_as_string", # age должен быть числом
            "model": "user",
            "data": {**valid_user, "age": "30"},  # age строкой
            "expected_valid": False,
            "error_class": "wrong_type",
        },
        {
            "name": "extra_field", # лишние поля запрещены
            "model": "user",
            "data": {**valid_user, "unknown": 123},  # лишнее поле
            "expected_valid": False,
            "error_class": "extra_field",
        },
        { 
            "name": "invalid_theme", # theme должен быть "light" или "dark"
            "model": "user",
            "data": {**valid_user, "settings": {**valid_user["settings"], "theme": "blue"}},  # неверный theme
            "expected_valid": False,
            "error_class": "constraint_violation",
        },
    ]

    # ---------------- TREE ----------------
    valid_tree = {
        "id": "root",
        "children": [
            {"id": "child1", "children": []},
            {"id": "child2", "children": []},
        ],
    }

    cases += [
        {
            "name": "tree_valid", # валидное дерево
            "model": "tree",
            "data": valid_tree,
            "expected_valid": True,
            "error_class": "valid",
        },
        {
            "name": "tree_missing_children", # children обязателен
            "model": "tree",
            "data": {"id": "root"},  # нет children
            "expected_valid": False,
            "error_class": "missing_required",
        },
        {
            "name": "tree_children_not_list", # children должен быть списком
            "model": "tree",
            "data": {"id": "root", "children": {}},  # children не список
            "expected_valid": False,
            "error_class": "wrong_type",
        },
        {
            "name": "tree_deep_invalid", # id должен быть строкой во всех узлах
            "model": "tree",
            "data": {"id": "root", "children": [{"id": 123, "children": []}]},  # id не строка
            "expected_valid": False,
            "error_class": "deep_error",
        },
    ]

    # ---------------- GRAPH ----------------
    valid_graph = {
        "nodes": [{"id": "n1"}, {"id": "n2"}, {"id": "n3"}],
        "edges": [{"from": "n1", "to": "n2"}, {"from": "n2", "to": "n3"}],
    }

    cases += [
        {
            "name": "graph_valid", # валидный граф
            "model": "graph",
            "data": valid_graph,
            "expected_valid": True,
            "error_class": "valid",
        },
        {
            "name": "graph_missing_nodes", # nodes обязателен
            "model": "graph",
            "data": {"edges": [{"from": "n1", "to": "n2"}]},  # нет nodes
            "expected_valid": False,
            "error_class": "missing_required",
        },
        {
            "name": "graph_duplicate_node_id", # id узлов должен быть уникален
            "model": "graph",
            "data": {
                "nodes": [{"id": "n1"}, {"id": "n1"}],  # дублирующийся id
                "edges": [{"from": "n1", "to": "n1"}],
            },
            "expected_valid": False,
            "error_class": "duplicate_id",
        },
        {
            "name": "graph_edge_to_missing_node", # ссылки в edges должны быть на существующие узлы
            "model": "graph",
            "data": {
                "nodes": [{"id": "n1"}, {"id": "n2"}],  # нет n999
                "edges": [{"from": "n1", "to": "n999"}],
            },
            "expected_valid": False,
            "error_class": "broken_reference",
        },
    ]

    return cases


# =========================================================
# Synthetic generators (valid)
# =========================================================

def generate_tree(depth: int, branching: int) -> Dict[str, Any]:
    """
    Генерирует валидное дерево заданной глубины и ветвистости.
    depth=1 -> только корень (дети пустые).
    """
    if depth < 1: 
        raise ValueError("depth must be >= 1")
    if branching < 0:
        raise ValueError("branching must be >= 0") 

    counter = 0

    def _make(level: int) -> Dict[str, Any]:
        nonlocal counter
        counter += 1
        node_id = f"n{level}_{counter}"
        if level >= depth:
            return {"id": node_id, "children": []}
        return {"id": node_id, "children": [_make(level + 1) for _ in range(branching)]}

    return _make(1)


def generate_graph(n_nodes: int, n_edges: int, seed: int = 1) -> Dict[str, Any]:
    """
    Генерирует валидный граф:
    nodes: [{id: "n0"}, ...]
    edges: [{from: "nX", to: "nY"}, ...] (всегда на существующие узлы)

    seed нужен для воспроизводимости.
    """
    if n_nodes < 1:
        raise ValueError("n_nodes must be >= 1")
    if n_edges < 0:
        raise ValueError("n_edges must be >= 0")

    rng = random.Random(seed)

    nodes = [{"id": f"n{i}"} for i in range(n_nodes)]
    ids = [n["id"] for n in nodes]

    edges: List[Dict[str, str]] = []
    for _ in range(n_edges):
        fr = rng.choice(ids)
        to = rng.choice(ids)
        edges.append({"from": fr, "to": to})

    return {"nodes": nodes, "edges": edges}


_ALLOWED_ROLES = ["user", "admin", "manager"]
_ALLOWED_THEMES = ["light", "dark"]
_NAMES = ["Alice", "Bob", "Charlie", "Diana", "Eve", "Frank", "Grace", "Heidi"]


def generate_user(seed: int, with_age: Optional[bool] = None) -> Dict[str, Any]:
    """
    Генерирует валидного "user" под наши правила (строго).
    

    with_age:
      - None -> случайно (иногда возраст отсутствует)
      - True/False -> принудительно
    """
    rng = random.Random(seed)
    name = rng.choice(_NAMES)
    user_id = rng.randint(1, 10_000_000)

    # простой валидный email 
    email = f"{name.lower()}{user_id % 1000}@example.com"

    theme = rng.choice(_ALLOWED_THEMES)
    # roles: непустой список допустимых значений
    roles_count = rng.randint(1, 3)
    roles = rng.sample(_ALLOWED_ROLES, k=roles_count)

    if with_age is None:
        include_age = rng.random() < 0.7  # 70% с возрастом, 30% без
    else:
        include_age = bool(with_age)

    user: Dict[str, Any] = {
        "id": user_id,
        "name": name,
        "email": email,
        "roles": roles,
        "settings": {
            "theme": theme,
            "notifications": {
                "email": bool(rng.getrandbits(1)),
                "sms": bool(rng.getrandbits(1)),
            },
        },
    }
    if include_age:
        user["age"] = rng.randint(0, 120)

    return user


# =========================================================
# Synthetic mutations (make invalid)
# =========================================================

def _deepcopy(x: Any) -> Any:
    return copy.deepcopy(x)


def mutate_user_make_invalid(valid_user: Dict[str, Any], kind: str) -> Dict[str, Any]:
    """
    Делает из валидного user один конкретный тип ошибки.
    kind -> (error_class):
      - missing_id -> missing_required
      - age_as_string -> wrong_type
      - extra_field -> extra_field
      - invalid_theme -> constraint_violation
      - missing_sms -> missing_required (вложенный required)
    """
    u = _deepcopy(valid_user)

    if kind == "missing_id":
        u.pop("id", None)
        return u

    if kind == "age_as_string":
        # если age нет — добавим, но неправильного типа
        u["age"] = "30"
        return u

    if kind == "extra_field":
        u["unknown"] = 123
        return u

    if kind == "invalid_theme":
        u["settings"]["theme"] = "blue"
        return u

    if kind == "missing_sms":
        # удаляем обязательное поле notifications.sms
        try:
            u["settings"]["notifications"].pop("sms", None)
        except Exception:
            pass
        return u

    raise ValueError(f"unknown user mutation kind: {kind}")


def mutate_tree_make_invalid(valid_tree: Dict[str, Any], kind: str) -> Dict[str, Any]:
    """
    Делает из валидного tree один конкретный тип ошибки.
    kind -> (error_class):
      - missing_children -> missing_required
      - children_not_list -> wrong_type
      - deep_id_not_str -> deep_error
    """
    t = _deepcopy(valid_tree)

    if kind == "missing_children":
        t.pop("children", None)
        return t

    if kind == "children_not_list":
        t["children"] = {}
        return t

    if kind == "deep_id_not_str":
        # пытаемся дойти до первого ребёнка и испортить id
        if isinstance(t.get("children"), list) and t["children"]:
            if isinstance(t["children"][0], dict):
                t["children"][0]["id"] = 123
        else:
            # если дерево без детей — испортим корень
            t["id"] = 123
        return t

    raise ValueError(f"unknown tree mutation kind: {kind}")


def mutate_graph_make_invalid(valid_graph: Dict[str, Any], kind: str) -> Dict[str, Any]: 
    """
    Делает из валидного graph один конкретный тип ошибки.
    kind -> (error_class):
      - missing_nodes -> missing_required
      - duplicate_node_id -> duplicate_id
      - broken_reference -> broken_reference
    """
    g = _deepcopy(valid_graph)

    if kind == "missing_nodes":
        g.pop("nodes", None)
        return g

    if kind == "duplicate_node_id":
        nodes = g.get("nodes")
        if isinstance(nodes, list) and len(nodes) >= 2:
            nodes[1]["id"] = nodes[0]["id"]
        return g

    if kind == "broken_reference":
        edges = g.get("edges")
        if isinstance(edges, list) and edges:
            # испортим последнюю связь, чтобы ошибка находилась глубже
            edges[-1]["to"] = "n_missing"
        else:
            g["edges"] = [{"from": "n0", "to": "n_missing"}]
        return g

    raise ValueError(f"unknown graph mutation kind: {kind}")


# =========================================================
# Synthetic dataset builder
# =========================================================

def build_synthetic_cases(
    n_valid_per_model: int,
    n_invalid_per_model: int,
    seed: int = 1,
    tree_depth: int = 5,
    tree_branching: int = 2,
    graph_nodes: int = 50,
    graph_edge_factor: int = 2,
) -> List[Dict[str, Any]]:
    """
    Генерирует список кейсов в том же формате, что и built-in:
      {name, model, data, expected_valid, error_class}

    Важно:
    - Валидные данные генерируются под те же правила.
    - Невалидные = "одна мутация -> один класс ошибки".
    - seed фиксирует воспроизводимость.
    """
    rng = random.Random(seed)
    cases: List[Dict[str, Any]] = []

    # -------- USER --------
    user_invalid_kinds = ["missing_id", "age_as_string", "extra_field", "invalid_theme", "missing_sms"]

    for i in range(n_valid_per_model):
        u = generate_user(seed=rng.randint(1, 10**9))
        cases.append(
            {
                "name": f"user_valid_{i+1}",
                "model": "user",
                "data": u,
                "expected_valid": True,
                "error_class": "valid",
            }
        )

    for i in range(n_invalid_per_model):
        base = generate_user(seed=rng.randint(1, 10**9))
        kind = user_invalid_kinds[i % len(user_invalid_kinds)]
        mutated = mutate_user_make_invalid(base, kind=kind)
        error_class = {
            "missing_id": "missing_required",
            "age_as_string": "wrong_type",
            "extra_field": "extra_field",
            "invalid_theme": "constraint_violation",
            "missing_sms": "missing_required",
        }[kind]
        cases.append(
            {
                "name": f"user_invalid_{kind}_{i+1}",
                "model": "user",
                "data": mutated,
                "expected_valid": False,
                "error_class": error_class,
            }
        )

    # -------- TREE --------
    tree_invalid_kinds = ["missing_children", "children_not_list", "deep_id_not_str"]

    for i in range(n_valid_per_model):
        # немного рандомим глубину (чтобы не были все одинаковые)
        depth = max(1, tree_depth + rng.randint(-2, 2))
        t = generate_tree(depth=depth, branching=tree_branching)
        cases.append(
            {
                "name": f"tree_valid_{i+1}_d{depth}",
                "model": "tree",
                "data": t,
                "expected_valid": True,
                "error_class": "valid",
            }
        )

    for i in range(n_invalid_per_model):
        depth = max(1, tree_depth + rng.randint(-2, 2))
        base = generate_tree(depth=depth, branching=tree_branching)
        kind = tree_invalid_kinds[i % len(tree_invalid_kinds)]
        mutated = mutate_tree_make_invalid(base, kind=kind)
        error_class = {
            "missing_children": "missing_required",
            "children_not_list": "wrong_type",
            "deep_id_not_str": "deep_error",
        }[kind]
        cases.append(
            {
                "name": f"tree_invalid_{kind}_{i+1}_d{depth}",
                "model": "tree",
                "data": mutated,
                "expected_valid": False,
                "error_class": error_class,
            }
        )

    # -------- GRAPH --------
    graph_invalid_kinds = ["missing_nodes", "duplicate_node_id", "broken_reference"]

    for i in range(n_valid_per_model):
        # немного рандомим размер графа вокруг graph_nodes
        n = max(2, graph_nodes + rng.randint(-10, 10))
        e = max(0, n * graph_edge_factor)
        g = generate_graph(n_nodes=n, n_edges=e, seed=rng.randint(1, 10**9))
        cases.append(
            {
                "name": f"graph_valid_{i+1}_n{n}_e{e}",
                "model": "graph",
                "data": g,
                "expected_valid": True,
                "error_class": "valid",
            }
        )

    for i in range(n_invalid_per_model):
        n = max(2, graph_nodes + rng.randint(-10, 10))
        e = max(0, n * graph_edge_factor)
        base = generate_graph(n_nodes=n, n_edges=e, seed=rng.randint(1, 10**9))
        kind = graph_invalid_kinds[i % len(graph_invalid_kinds)]
        mutated = mutate_graph_make_invalid(base, kind=kind)
        error_class = {
            "missing_nodes": "missing_required",
            "duplicate_node_id": "duplicate_id",
            "broken_reference": "broken_reference",
        }[kind]
        cases.append(
            {
                "name": f"graph_invalid_{kind}_{i+1}_n{n}_e{e}",
                "model": "graph",
                "data": mutated,
                "expected_valid": False,
                "error_class": error_class,
            }
        )

    return cases
