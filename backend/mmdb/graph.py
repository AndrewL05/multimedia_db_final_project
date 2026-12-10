#Plain graph types shared by every matching and scoring module.

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class QueryVertex:
    var: str
    label: str


@dataclass(frozen=True)
class QueryEdge:
    src: str
    predicate: str
    dst: str


@dataclass(frozen=True)
class QueryGraph:
    vertices: tuple[QueryVertex, ...]
    edges: tuple[QueryEdge, ...]


@dataclass(frozen=True)
class SceneObject:
    id: int
    label: str
    box: tuple[int, int, int, int]  # x, y, width, height


@dataclass(frozen=True)
class SceneRelation:
    src: int
    predicate: str
    dst: int


@dataclass(frozen=True)
class SceneGraph:
    image_id: int
    objects: tuple[SceneObject, ...]
    relations: tuple[SceneRelation, ...]


@dataclass(frozen=True)
class Compat:
    """Whether a query term accepts a scene term. Arguments are (query, scene)."""

    label_ok: Callable[[str, str], bool]
    pred_ok: Callable[[str, str], bool]


EXACT_COMPAT = Compat(lambda q, s: q == s, lambda q, s: q == s)
