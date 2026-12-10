"""Label and predicate normalisation, and the one-way general-to-specific compatibility."""
from __future__ import annotations

import re

from .graph import Compat, QueryEdge, QueryGraph, QueryVertex

_ARTICLES = {"a", "an", "the"}

_PREDICATE_SYNONYMS = {
    "inside": "in",
    "wears": "wearing",
    "beside": "next to",
    "by": "next to",
    "on top of": "on",
}

_PLURALS = {
    "men": "man",
    "women": "woman",
    **{
        p: p[:-1]
        for p in (
            "boys girls persons cars dogs cats horses trees roads trains "
            "windows umbrellas hats shirts tables"
        ).split()
    },
    "buses": "bus",
    "benches": "bench",
}

_LABEL_EXPANSION = {"person": frozenset({"person", "man", "woman", "boy", "girl", "people"})}
_PREDICATE_EXPANSION = {
    "in": frozenset({"in", "sitting in"}),
    "on": frozenset({"on", "sitting on", "standing on"}),
}


def _clean(raw: str) -> str:
    words = re.sub(r"\s+", " ", raw.strip().lower()).split(" ")
    while words and words[0] in _ARTICLES:
        words.pop(0)
    while words and words[-1] in _ARTICLES:
        words.pop()
    return " ".join(words)


def norm_label(raw: str) -> str:
    text = _clean(raw)
    return _PLURALS.get(text, text)


def norm_predicate(raw: str) -> str:
    text = _clean(raw)
    return _PREDICATE_SYNONYMS.get(text, text)


def expand_label(q: str) -> frozenset[str]:
    return _LABEL_EXPANSION.get(q, frozenset({q}))


def expand_predicate(q: str) -> frozenset[str]:
    return _PREDICATE_EXPANSION.get(q, frozenset({q}))


COMPAT = Compat(
    label_ok=lambda q, s: s in expand_label(q),
    pred_ok=lambda q, s: s in expand_predicate(q),
)


def normalize_query(q: QueryGraph) -> QueryGraph:
    return QueryGraph(
        tuple(QueryVertex(v.var, norm_label(v.label)) for v in q.vertices),
        tuple(QueryEdge(e.src, norm_predicate(e.predicate), e.dst) for e in q.edges),
    )
