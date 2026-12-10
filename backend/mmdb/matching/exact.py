"""Exact subgraph matching: does the query pattern occur inside one scene?

Every query variable must map to a distinct scene object with a compatible label,
and every query edge must be present with compatible predicate and direction.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Literal

from ..budget import Budget
from ..graph import EXACT_COMPAT, Compat, QueryGraph, SceneGraph


@dataclass(frozen=True)
class ExactOutcome:
    status: Literal["exact", "none", "interrupted"]
    mapping: dict[str, int] | None


def order_variables(q: QueryGraph, candidates: dict[str, list[int]]) -> list[str]:
    """Fewest candidates first, then variables linked to those already chosen."""
    remaining = {v.var for v in q.vertices}
    linked: dict[str, set[str]] = {v: set() for v in remaining}
    for e in q.edges:
        linked[e.src].add(e.dst)
        linked[e.dst].add(e.src)
    order: list[str] = []
    while remaining:
        chosen = set(order)
        pick = min(
            remaining,
            key=lambda v: (-len(linked[v] & chosen), len(candidates[v]), v),
        )
        order.append(pick)
        remaining.discard(pick)
    return order


def find_exact(
    q: QueryGraph,
    s: SceneGraph,
    compat: Compat = EXACT_COMPAT,
    budget: Budget | None = None,
) -> ExactOutcome:
    budget = budget or Budget()
    label_of = {v.var: v.label for v in q.vertices}
    candidates = {
        var: [o.id for o in s.objects if compat.label_ok(label, o.label)]
        for var, label in label_of.items()
    }
    if any(not ids for ids in candidates.values()):
        return ExactOutcome("none", None)

    predicates: dict[tuple[int, int], list[str]] = defaultdict(list)
    for r in s.relations:
        predicates[(r.src, r.dst)].append(r.predicate)

    order = order_variables(q, candidates)
    position = {var: i for i, var in enumerate(order)}
    # Edges become checkable at the later of their two variables.
    checks: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for e in q.edges:
        later = e.src if position[e.src] > position[e.dst] else e.dst
        checks[later].append((e.src, e.predicate, e.dst))

    mapping: dict[str, int] = {}
    used: set[int] = set()
    interrupted = False

    def edges_hold(var: str) -> bool:
        for src, predicate, dst in checks[var]:
            found = predicates.get((mapping[src], mapping[dst]), ())
            if not any(compat.pred_ok(predicate, p) for p in found):
                return False
        return True

    def search(depth: int) -> bool:
        nonlocal interrupted
        if depth == len(order):
            return True
        var = order[depth]
        for obj_id in candidates[var]:
            if obj_id in used:
                continue
            if not budget.tick():
                interrupted = True
                return False
            mapping[var] = obj_id
            used.add(obj_id)
            if edges_hold(var) and search(depth + 1):
                return True
            used.discard(obj_id)
            del mapping[var]
            if interrupted:
                return False
        return False

    if search(0):
        return ExactOutcome("exact", dict(mapping))
    return ExactOutcome("interrupted" if interrupted else "none", None)
