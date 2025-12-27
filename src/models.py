"""
models.py

Зачем нужен файл:
- описания моделей (user / tree / graph) для 4 валидаторов
- единый интерфейс:
  validate(data, model) -> (ok, err_text, err_info)
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Tuple, Optional, Literal, Set

import jsonschema
from jsonschema import Draft202012Validator

from pydantic import (
    BaseModel,
    ValidationError as PydanticValidationError,
    ConfigDict,
    Field,
    field_validator,
)

from marshmallow import (
    Schema,
    fields,
    validate as ma_validate,
    ValidationError as MaValidationError,
    RAISE,
    pre_load,
    validates_schema,
)

from cerberus import Validator as CerberusValidator


# =========================================================
# Общая семантическая проверка для GRAPH
# =========================================================

def check_graph_semantics(data: Any) -> Tuple[bool, str, Dict[str, Any]]:
    """
    Логические правила:
    1) id узлов уникальны
    2) каждая связь edges[i] ссылается на существующие nodes id
    3) id/from/to должны быть непустыми строками

    Возвращает (ok, message, info_with_path)
    """
    if not isinstance(data, dict):
        return False, "graph must be an object", {"path": []}

    nodes = data.get("nodes")
    edges = data.get("edges")

    if not isinstance(nodes, list) or not isinstance(edges, list):
        return False, "nodes and edges must be arrays", {"path": []}

    ids: List[str] = []
    for i, n in enumerate(nodes):
        if not isinstance(n, dict) or "id" not in n:
            return False, "node must be object with id", {"path": ["nodes", i]}
        if not isinstance(n["id"], str) or not n["id"].strip():
            return False, "node.id must be non-empty string", {"path": ["nodes", i, "id"]}
        ids.append(n["id"])

    seen: Set[str] = set()
    for i, node_id in enumerate(ids):
        if node_id in seen:
            return False, "duplicate node id", {"path": ["nodes", i, "id"], "id": node_id}
        seen.add(node_id)

    for i, e in enumerate(edges):
        if not isinstance(e, dict):
            return False, "edge must be object", {"path": ["edges", i]}
        fr = e.get("from")
        to = e.get("to")
        if not isinstance(fr, str) or not fr.strip():
            return False, "edge.from must be non-empty string", {"path": ["edges", i, "from"]}
        if not isinstance(to, str) or not to.strip():
            return False, "edge.to must be non-empty string", {"path": ["edges", i, "to"]}
        if fr not in seen:
            return False, "edge.from references missing node", {"path": ["edges", i, "from"], "id": fr}
        if to not in seen:
            return False, "edge.to references missing node", {"path": ["edges", i, "to"], "id": to}

    return True, "", {}


# =========================================================
# JSONSCHEMA
# =========================================================

JSONSCHEMA_USER: Dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema", # версия схемы
    "type": "object",
    "additionalProperties": False, # запрет лишних полей
    "required": ["id", "name", "email", "roles", "settings"], # обязательные поля
    "properties": { # описание полей
        "id": {"type": "integer", "minimum": 1}, 
        "name": {"type": "string", "minLength": 1, "maxLength": 100}, 
        "email": {"type": "string", "pattern": ".+@.+"}, 
        "age": {"type": "integer", "minimum": 0, "maximum": 120},
        "roles": { 
            "type": "array",
            "minItems": 1,
            "items": {"type": "string", "enum": ["user", "admin", "manager"]},
        },
        "settings": { # описание настроек пользователя
            "type": "object",
            "additionalProperties": False,
            "required": ["theme", "notifications"],
            "properties": {
                "theme": {"type": "string", "enum": ["light", "dark"]},
                "notifications": { 
                    "type": "object",
                    "additionalProperties": False,
                    "required": ["email", "sms"], 
                    "properties": {
                        "email": {"type": "boolean"},
                        "sms": {"type": "boolean"},
                    },
                },
            },
        },
    },
}

JSONSCHEMA_TREE: Dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["id", "children"],
    "additionalProperties": False,
    "properties": {
        "id": {"type": "string", "minLength": 1},
        "children": {"type": "array", "items": {"$ref": "#"}},
    },
}

JSONSCHEMA_GRAPH: Dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "type": "object",
    "required": ["nodes", "edges"],
    "additionalProperties": False,
    "properties": {
        "nodes": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["id"],
                "additionalProperties": False,
                "properties": {"id": {"type": "string", "minLength": 1}},
            },
        },
        "edges": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["from", "to"],
                "additionalProperties": False,
                "properties": {
                    "from": {"type": "string", "minLength": 1},
                    "to": {"type": "string", "minLength": 1},
                },
            },
        },
    },
}

JS_USER_VALIDATOR = Draft202012Validator(JSONSCHEMA_USER) 
JS_TREE_VALIDATOR = Draft202012Validator(JSONSCHEMA_TREE) 
JS_GRAPH_VALIDATOR = Draft202012Validator(JSONSCHEMA_GRAPH)


def validate_jsonschema(data: Any, model: str) -> Tuple[bool, str, Dict[str, Any]]: # (ok, err_text, err_info)
    try:
        if model == "user":
            JS_USER_VALIDATOR.validate(data)
            return True, "", {}
        if model == "tree":
            JS_TREE_VALIDATOR.validate(data)
            return True, "", {}
        if model == "graph":
            JS_GRAPH_VALIDATOR.validate(data)
            ok, msg, info = check_graph_semantics(data)
            if not ok:
                return False, msg, info
            return True, "", {}
        return False, "unknown model", {"path": []}
    except jsonschema.exceptions.ValidationError as e:
        info = {"path": list(e.path), "validator": e.validator, "message": e.message}
        return False, e.message, info


# =========================================================
# PYDANTIC (строго)
# =========================================================

_EMAIL_RE = re.compile(r".+@.+")


class NotificationsModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    email: bool
    sms: bool


class SettingsModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    theme: Literal["light", "dark"]
    notifications: NotificationsModel


class UserModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")

    id: int
    name: str
    email: str
    age: Optional[int] = None
    roles: List[Literal["user", "admin", "manager"]]
    settings: SettingsModel

    @field_validator("id") 
    @classmethod
    def id_positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("id must be positive")
        return v

    @field_validator("name")
    @classmethod
    def name_non_empty(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("name must be non-empty")
        if len(v) > 100:
            raise ValueError("name too long")
        return v

    @field_validator("email")
    @classmethod
    def email_simple(cls, v: str) -> str:
        if not isinstance(v, str) or not _EMAIL_RE.match(v):
            raise ValueError("email invalid")
        return v

    @field_validator("age")
    @classmethod
    def age_range(cls, v: Optional[int]) -> Optional[int]:
        if v is None:
            return v
        if not (0 <= v <= 120):
            raise ValueError("age out of range")
        return v

    @field_validator("roles")
    @classmethod
    def roles_non_empty(cls, v: List[Any]) -> List[Any]:
        if not isinstance(v, list) or len(v) == 0:
            raise ValueError("roles must be non-empty list")
        return v


class TreeNode(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    id: str
    children: List["TreeNode"]

    @field_validator("id")
    @classmethod
    def tree_id_non_empty(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("id must be non-empty string")
        return v


TreeNode.model_rebuild()


class GraphNode(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    id: str

    @field_validator("id")
    @classmethod
    def graph_id_non_empty(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("id must be non-empty string")
        return v


class GraphEdge(BaseModel):
    # ФИКС: корректный alias для ключа "from"
    model_config = ConfigDict(strict=True, extra="forbid", populate_by_name=True)
    from_: str = Field(alias="from")
    to: str

    @field_validator("from_")
    @classmethod
    def from_non_empty(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("from must be non-empty string")
        return v

    @field_validator("to")
    @classmethod
    def to_non_empty(cls, v: str) -> str:
        if not isinstance(v, str) or not v.strip():
            raise ValueError("to must be non-empty string")
        return v


class GraphModel(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    nodes: List[GraphNode]
    edges: List[GraphEdge]


def validate_pydantic(data: Any, model: str) -> Tuple[bool, str, Dict[str, Any]]:
    try:
        if model == "user":
            UserModel.model_validate(data)
            return True, "", {}
        if model == "tree":
            TreeNode.model_validate(data)
            return True, "", {}
        if model == "graph":
            # 1) структура + типы
            GraphModel.model_validate(data)
            # 2) семантика ссылок/дубликатов (с path)
            ok, msg, info = check_graph_semantics(data)
            if not ok:
                return False, msg, info
            return True, "", {}
        return False, "unknown model", {"path": []}
    except PydanticValidationError as e:
        # короткий текст + детали для has_path
        return False, str(e).splitlines()[0], {"errors": e.errors()}
    except ValueError as e:
        return False, str(e), {"path": []}


# =========================================================
# MARSHMALLOW (строго)
# =========================================================

def _is_int_strict(x: Any) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


class NotificationsSchema(Schema):
    class Meta:
        unknown = RAISE

    email = fields.Boolean(required=True)
    sms = fields.Boolean(required=True)


class SettingsSchema(Schema):
    class Meta:
        unknown = RAISE

    theme = fields.String(required=True, validate=ma_validate.OneOf(["light", "dark"]))
    notifications = fields.Nested(NotificationsSchema, required=True)


class UserSchema(Schema):
    class Meta:
        unknown = RAISE

    id = fields.Integer(required=True, validate=ma_validate.Range(min=1))
    name = fields.String(required=True, validate=ma_validate.Length(min=1, max=100))
    email = fields.String(required=True, validate=ma_validate.Regexp(".+@.+"))
    age = fields.Integer(required=False, allow_none=True, validate=ma_validate.Range(min=0, max=120))
    roles = fields.List(
        fields.String(validate=ma_validate.OneOf(["user", "admin", "manager"])),
        required=True,
        validate=ma_validate.Length(min=1),
    )
    settings = fields.Nested(SettingsSchema, required=True)

    @pre_load
    def strict_types(self, data: Any, **kwargs):
        if not isinstance(data, dict):
            raise MaValidationError("data must be object")
        if "id" in data and not _is_int_strict(data["id"]):
            raise MaValidationError({"id": ["must be integer (strict)"]})
        if "age" in data and data["age"] is not None and not _is_int_strict(data["age"]):
            raise MaValidationError({"age": ["must be integer (strict)"]})
        if "roles" in data and not isinstance(data["roles"], list):
            raise MaValidationError({"roles": ["must be list (strict)"]})
        return data


class TreeSchema(Schema):
    class Meta:
        unknown = RAISE

    id = fields.String(required=True, validate=ma_validate.Length(min=1))
    children = fields.List(fields.Nested(lambda: TreeSchema()), required=True)

    @pre_load
    def strict_tree_types(self, data: Any, **kwargs):
        if not isinstance(data, dict):
            raise MaValidationError("tree node must be object")
        if "id" in data and not isinstance(data["id"], str):
            raise MaValidationError({"id": ["must be string (strict)"]})
        if "children" in data and not isinstance(data["children"], list):
            raise MaValidationError({"children": ["must be list (strict)"]})
        return data


class GraphNodeSchema(Schema):
    class Meta:
        unknown = RAISE

    id = fields.String(required=True, validate=ma_validate.Length(min=1))


class GraphEdgeSchema(Schema):
    class Meta:
        unknown = RAISE

    from_ = fields.String(data_key="from", required=True, validate=ma_validate.Length(min=1))
    to = fields.String(required=True, validate=ma_validate.Length(min=1))


class GraphSchema(Schema):
    class Meta:
        unknown = RAISE

    nodes = fields.List(fields.Nested(GraphNodeSchema), required=True)
    edges = fields.List(fields.Nested(GraphEdgeSchema), required=True)

    @validates_schema
    def validate_semantics(self, data, **kwargs):
        graph = {
            "nodes": [{"id": n["id"]} for n in data.get("nodes", [])],
            "edges": [{"from": e["from_"], "to": e["to"]} for e in data.get("edges", [])],
        }
        ok, msg, _ = check_graph_semantics(graph)
        if not ok:
            raise MaValidationError(msg)


USER_SCHEMA = UserSchema()
TREE_SCHEMA = TreeSchema()
GRAPH_SCHEMA = GraphSchema()


def validate_marshmallow(data: Any, model: str) -> Tuple[bool, str, Dict[str, Any]]:
    try:
        if model == "user":
            USER_SCHEMA.load(data)
            return True, "", {}
        if model == "tree":
            TREE_SCHEMA.load(data)
            return True, "", {}
        if model == "graph":
            GRAPH_SCHEMA.load(data)
            return True, "", {}
        return False, "unknown model", {"path": []}
    except MaValidationError as e:
        text = str(e)
        return False, text.splitlines()[0], {"messages": getattr(e, "messages", {})}


# =========================================================
# CERBERUS
# =========================================================

CERBERUS_USER: Dict[str, Any] = {
    "id": {"type": "integer", "min": 1, "required": True},
    "name": {"type": "string", "minlength": 1, "maxlength": 100, "required": True},
    "email": {"type": "string", "regex": ".+@.+", "required": True},
    "age": {"type": "integer", "min": 0, "max": 120, "required": False},
    "roles": {"type": "list", "schema": {"type": "string"}, "minlength": 1, "required": True},
    "settings": {
        "type": "dict",
        "required": True,
        "allow_unknown": False,
        "schema": {
            "theme": {"type": "string", "allowed": ["light", "dark"], "required": True},
            "notifications": {
                "type": "dict",
                "required": True,
                "allow_unknown": False,
                "schema": {
                    "email": {"type": "boolean", "required": True},
                    "sms": {"type": "boolean", "required": True},
                },
            },
        },
    },
}


class TreeCerberusValidator(CerberusValidator):
    def _check_with_tree_children(self, field, value):
        if not isinstance(value, list):
            self._error(field, "children must be a list")
            return
        for i, child in enumerate(value):
            if not isinstance(child, dict):
                self._error(field, f"child[{i}] must be an object")
                continue
            extra = set(child.keys()) - {"id", "children"}
            if extra:
                self._error(field, f"child[{i}] has unknown keys: {sorted(extra)}")
            if "id" not in child or not isinstance(child["id"], str) or not child["id"].strip():
                self._error(field, f"child[{i}].id must be a non-empty string")
            if "children" not in child or not isinstance(child["children"], list):
                self._error(field, f"child[{i}].children must be a list")
            else:
                self._check_with_tree_children(field, child["children"])


CERBERUS_TREE: Dict[str, Any] = {
    "id": {"type": "string", "required": True, "minlength": 1},
    "children": {"type": "list", "required": True, "check_with": "tree_children"},
}

CERBERUS_GRAPH: Dict[str, Any] = {
    "nodes": {
        "type": "list",
        "required": True,
        "schema": {
            "type": "dict",
            "allow_unknown": False,
            "schema": {
                "id": {"type": "string", "required": True, "minlength": 1},
            },
        },
    },
    "edges": {
        "type": "list",
        "required": True,
        "schema": {
            "type": "dict",
            "allow_unknown": False,
            "schema": {
                "from": {"type": "string", "required": True, "minlength": 1},
                "to": {"type": "string", "required": True, "minlength": 1},
            },
        },
    },
}

CERB_USER_VALIDATOR = CerberusValidator(CERBERUS_USER, allow_unknown=False, require_all=False)
CERB_TREE_VALIDATOR = TreeCerberusValidator(CERBERUS_TREE, allow_unknown=False, require_all=False)
CERB_GRAPH_VALIDATOR = CerberusValidator(CERBERUS_GRAPH, allow_unknown=False, require_all=False)


def validate_cerberus(data: Any, model: str) -> Tuple[bool, str, Dict[str, Any]]:
    v = CERB_USER_VALIDATOR if model == "user" else CERB_TREE_VALIDATOR if model == "tree" else CERB_GRAPH_VALIDATOR

    if model not in ("user", "tree", "graph"):
        return False, "unknown model", {"path": []}

    if not v.validate(data):
        return False, str(v.errors), {"errors": v.errors}

    if model == "graph":
        ok, msg, info = check_graph_semantics(data)
        if not ok:
            return False, msg, info

    return True, "", {}


# =========================================================
# Реестр валидаторов
# =========================================================

VALIDATORS = {
    "jsonschema": validate_jsonschema,
    "pydantic": validate_pydantic,
    "marshmallow": validate_marshmallow,
    "cerberus": validate_cerberus,
}
