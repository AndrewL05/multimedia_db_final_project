"""Constrained graph edit cost: how many changes make the query appear in a scene.

cost = query variables left unmapped + query edges left unsatisfied, minimised over all
partial one-to-one mappings of variables to scene objects. Extra scene objects and
relations are free. This is a one-sided cost for finding a query inside a scene, not
unrestricted graph edit distance.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Mapping

from ..budget import Budget
from ..graph import EXACT_COMPAT, Compat, QueryGraph, SceneGraph
from ..scoring.overlap import Feature
from .assign import max_assignment
from .exact import order_variables


@dataclass(frozen=True)
class CostResult:
    cost: int  # an upper bound when complete is False
    mapping: dict[str, int]  # only variables that were mapped
    satisfied: tuple[int, ...]  # indexes into q.edges
    complete: bool


def edit_cost(
    q: QueryGraph,
    s: SceneGraph,
    compat: Compat = EXACT_COMPAT,
    budget: Budget | None = None,
) -> CostResult:
    budget = budget or Budget()
    label_of = {v.var: v.label for v in q.vertices}
    candidates = {
        var: [o.id for o in s.objects if compat.label_ok(label, o.label)]
        for var, label in label_of.items()
    }
    predicates: dict[tuple[int, int], list[str]] = defaultdict(list)
    for r in s.relations:
        predicates[(r.src, r.dst)].append(r.predicate)

    # An edge no scene relation could ever satisfy is lost in every mapping.
    labels = {o.id: o.label for o in s.objects}
    feasible = [
        any(
            compat.pred_ok(e.predicate, r.predicate)
            and compat.label_ok(label_of[e.src], labels[r.src])
            and compat.label_ok(label_of[e.dst], labels[r.dst])
            for r in s.relations
        )
        for e in q.edges
    ]
    floor = feasible.count(False)

    order = order_variables(q, candidates)
    position = {var: i for i, var in enumerate(order)}
    checks: dict[str, list[int]] = defaultdict(list)
    for index, e in enumerate(q.edges):
        later = e.src if position[e.src] > position[e.dst] else e.dst
        checks[later].append(index)

    best_cost = len(q.vertices) + len(q.edges)
    best_mapping: dict[str, int] = {}
    best_satisfied: tuple[int, ...] = ()
    mapping: dict[str, int | None] = {}
    satisfied: list[int] = []
    used: set[int] = set()
    interrupted = False
    done = False

    def settle(var: str) -> int:
        """Cost of the edges that become decidable at var; records the satisfied ones."""
        lost = 0
        for index in checks[var]:
            e = q.edges[index]
            a, b = mapping[e.src], mapping[e.dst]
            if a is not None and b is not None and any(
                compat.pred_ok(e.predicate, p) for p in predicates.get((a, b), ())
            ):
                satisfied.append(index)
            else:
                lost += 1
        return lost

    def search(depth: int, cost: int) -> None:
        nonlocal best_cost, best_mapping, best_satisfied, interrupted, done
        if cost >= best_cost:
            return
        if depth == len(order):
            best_cost = cost
            best_mapping = {v: o for v, o in mapping.items() if o is not None}
            best_satisfied = tuple(sorted(satisfied))
            done = cost <= floor
            return
        var = order[depth]
        for choice in [*candidates[var], None]:
            if choice is not None and choice in used:
                continue
            if not budget.tick():
                interrupted = True
                return
            mark = len(satisfied)
            mapping[var] = choice
            if choice is not None:
                used.add(choice)
            search(depth + 1, cost + (1 if choice is None else 0) + settle(var))
            if choice is not None:
                used.discard(choice)
            del mapping[var]
            del satisfied[mark:]
            if interrupted or done:
                return

    search(0, 0)
    return CostResult(best_cost, best_mapping, best_satisfied, complete=not interrupted)


def lower_bound(
    q: QueryGraph,
    label_counts: Mapping[str, int],
    features: Mapping[Feature, int],
    compat: Compat = EXACT_COMPAT,
) -> int:
    """Cheap lower bound on edit_cost from a photo's label counts and relation features.

    Counts query variables that cannot be matched one-to-one to compatible photo labels,
    plus query edges for which the photo has no compatible feature at all. Both are lost
    in every mapping, so the sum never exceeds the true cost.
    """
    label_of = {v.var: v.label for v in q.vertices}
    options = [[l for l in label_counts if compat.label_ok(v.label, l)] for v in q.vertices]
    unmapped = len(q.vertices) - max_assignment(options, label_counts)
    present = [f for f, n in features.items() if n > 0]
    missing = sum(
        not any(
            compat.label_ok(label_of[e.src], f[0])
            and compat.pred_ok(e.predicate, f[1])
            and compat.label_ok(label_of[e.dst], f[2])
            for f in present
        )
        for e in q.edges
    )
    return unmapped + missing
