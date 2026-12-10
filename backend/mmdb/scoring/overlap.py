"""Relation overlap: how many query relationships a photo has, ignoring shared objects."""
from __future__ import annotations

from collections import Counter
from typing import Mapping

from ..graph import EXACT_COMPAT, Compat, QueryGraph, SceneGraph

Feature = tuple[str, str, str]  # (subject label, predicate, object label)


def scene_features(s: SceneGraph) -> Counter[Feature]:
    label = {o.id: o.label for o in s.objects}
    return Counter(
        (label[r.src], r.predicate, label[r.dst])
        for r in s.relations
        if r.src in label and r.dst in label
    )


def relation_overlap(
    q: QueryGraph,
    features: Mapping[Feature, int],
    compat: Compat = EXACT_COMPAT,
) -> float:
    """Fraction of query edges matched one-to-one to distinct feature instances."""
    label = {v.var: v.label for v in q.vertices}
    wanted = [(label[e.src], e.predicate, label[e.dst]) for e in q.edges]
    if not wanted:
        return 0.0
    cap = {f: min(n, len(wanted)) for f, n in features.items() if n > 0}
    options = [
        [
            f
            for f in cap
            if compat.label_ok(sl, f[0]) and compat.pred_ok(p, f[1]) and compat.label_ok(ol, f[2])
        ]
        for sl, p, ol in wanted
    ]
    holders: dict[Feature, list[int]] = {f: [] for f in cap}

    def place(i: int, seen: set[Feature]) -> bool:
        for f in options[i]:
            if f in seen:
                continue
            seen.add(f)
            if len(holders[f]) < cap[f]:
                holders[f].append(i)
                return True
            for j in holders[f]:
                if place(j, seen):
                    holders[f].remove(j)
                    holders[f].append(i)
                    return True
        return False

    matched = sum(place(i, set()) for i in range(len(wanted)))
    return matched / len(wanted)
