"""Candidate retrieval: which images are worth scoring for a query and measure."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Literal

from .graph import QueryGraph
from .index import IndexStore
from .normalize import expand_label
from .scoring.overlap import Feature

Measure = Literal["objects", "overlap", "edit"]


@dataclass
class Candidates:
    exact: set[int]
    labels: dict[int, dict[str, int]] = field(default_factory=dict)
    features: dict[int, dict[Feature, int]] = field(default_factory=dict)


def retrieve(store: IndexStore, q: QueryGraph, measure: Measure) -> Candidates:
    out = Candidates(exact=store.exact_candidates(q))
    if measure in ("objects", "edit"):
        wanted = set().union(*(expand_label(v.label) for v in q.vertices))
        labels: dict[int, dict[str, int]] = defaultdict(dict)
        for image_id, label, n in store.label_rows(wanted):
            labels[image_id][label] = n
        out.labels = dict(labels)
    if measure in ("overlap", "edit"):
        features: dict[int, dict[Feature, int]] = defaultdict(dict)
        for image_id, f, n in store.feature_rows(q):
            features[image_id][f] = n
        out.features = dict(features)
    return out
