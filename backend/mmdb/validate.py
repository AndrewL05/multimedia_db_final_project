"""Turn an untrusted request payload into a validated QueryGraph."""
from __future__ import annotations

from .graph import QueryEdge, QueryGraph, QueryVertex

MAX_VERTICES = 6
MAX_EDGES = 8
MAX_TEXT = 50


class QueryError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


def _text(value: object, what: str) -> str:
    if not isinstance(value, str):
        raise QueryError("bad_request", f"{what} must be text")
    value = value.strip()
    if not value:
        raise QueryError("bad_request", f"{what} must not be blank")
    if len(value) > MAX_TEXT:
        raise QueryError("bad_request", f"{what} is longer than {MAX_TEXT} characters")
    return value


def _item(raw: object, keys: tuple[str, ...], what: str) -> dict[str, str]:
    if not isinstance(raw, dict):
        raise QueryError("bad_request", f"each {what} must be an object")
    return {k: _text(raw.get(k), f"{what} {k}") for k in keys}


def _connected(vertices: list[QueryVertex], edges: list[QueryEdge]) -> bool:
    neighbours: dict[str, set[str]] = {v.var: set() for v in vertices}
    for e in edges:
        neighbours[e.src].add(e.dst)
        neighbours[e.dst].add(e.src)
    seen = {vertices[0].var}
    stack = [vertices[0].var]
    while stack:
        for n in neighbours[stack.pop()] - seen:
            seen.add(n)
            stack.append(n)
    return len(seen) == len(vertices)


def parse_query(payload: object) -> QueryGraph:
    if not isinstance(payload, dict):
        raise QueryError("bad_request", "query must be an object")
    raw_vertices, raw_edges = payload.get("vertices"), payload.get("edges")
    if not isinstance(raw_vertices, list) or not isinstance(raw_edges, list):
        raise QueryError("bad_request", "query needs a list of vertices and a list of edges")

    # Sizes are checked before any element is read, so huge lists cost nothing.
    if not raw_edges:
        raise QueryError("no_edges", "add at least one relationship")
    if len(raw_vertices) > MAX_VERTICES:
        raise QueryError("too_many_vertices", f"at most {MAX_VERTICES} objects")
    if len(raw_edges) > MAX_EDGES:
        raise QueryError("too_many_edges", f"at most {MAX_EDGES} relationships")

    vertices = []
    for raw in raw_vertices:
        item = _item(raw, ("var", "label"), "object")
        vertices.append(QueryVertex(item["var"], item["label"]))
    edges = []
    for raw in raw_edges:
        item = _item(raw, ("src", "predicate", "dst"), "relationship")
        edges.append(QueryEdge(item["src"], item["predicate"], item["dst"]))

    names = [v.var for v in vertices]
    if len(set(names)) != len(names):
        raise QueryError("duplicate_var", "two objects share the same variable name")
    known = set(names)
    seen_edges = set()
    for e in edges:
        if e.src not in known or e.dst not in known:
            raise QueryError("unknown_var", "a relationship uses an object that does not exist")
        if e.src == e.dst:
            raise QueryError("self_relation", "an object cannot relate to itself")
        if e in seen_edges:
            raise QueryError("duplicate_edge", "the same relationship appears twice")
        seen_edges.add(e)
    if not vertices or not _connected(vertices, edges):
        raise QueryError("not_connected", "all objects must be linked by relationships")
    return QueryGraph(tuple(vertices), tuple(edges))
