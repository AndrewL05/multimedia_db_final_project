"""Search: verify exact candidates, score near candidates, rank, and report limits hit."""
from __future__ import annotations

import bisect
import hashlib
import time
from dataclasses import dataclass, replace
from typing import Iterator, Sequence

from .budget import Budget
from .candidates import Candidates, Measure, retrieve
from .graph import QueryGraph, SceneGraph
from .index import IndexStore
from .matching.edit_cost import CostResult, edit_cost, lower_bound
from .matching.exact import find_exact
from .normalize import COMPAT
from .scoring.object_counts import cosine_from_stats
from .scoring.overlap import relation_overlap

GRAPH_CHUNK = 100


@dataclass(frozen=True)
class Limits:
    max_near_scored: int = 5000
    max_steps: int = 100_000
    time_budget_s: float = 1.5


@dataclass(frozen=True)
class Hit:
    image_id: int
    status: str  # exact | near | unverified
    score: float  # cosine, overlap, or edit cost
    mapping: dict[str, int]
    satisfied: tuple[int, ...]
    bound: bool = False  # True when score is a lower bound rather than a computed value


@dataclass(frozen=True)
class Metrics:
    candidates: int
    exact_count: int
    near_count: int  # non-exact candidates that passed the measure's filter
    retrieval_ms: float
    verification_ms: float
    scoring_ms: float
    total_ms: float


@dataclass(frozen=True)
class SearchResult:
    results: list[Hit]
    metrics: Metrics
    incomplete: list[str]
    unexamined: int


def tie_key(image_id: int) -> int:
    return int.from_bytes(hashlib.blake2b(f"2026:{image_id}".encode()).digest()[:8], "big")


def _ms(start: float) -> float:
    return (time.perf_counter() - start) * 1000


def _graph_batches(store: IndexStore, ids: Sequence[int]) -> Iterator[tuple[int, SceneGraph | None]]:
    for i in range(0, len(ids), GRAPH_CHUNK):
        chunk = ids[i:i + GRAPH_CHUNK]
        graphs = store.load_graphs(chunk)
        for image_id in chunk:
            yield image_id, graphs.get(image_id)


def search(
    store: IndexStore,
    q: QueryGraph,
    measure: Measure,
    limits: Limits = Limits(),
    offset: int = 0,
    limit: int = 24,
) -> SearchResult:
    t_start = time.perf_counter()
    cand = retrieve(store, q, measure)
    retrieval_ms = _ms(t_start)
    deadline = time.perf_counter() + limits.time_budget_s
    incomplete: list[str] = []

    def flag(reason: str | None) -> None:
        if reason and reason not in incomplete:
            incomplete.append(reason)

    # 1. Verify every exact candidate, whatever the measure.
    t_verify = time.perf_counter()
    exact_hits: dict[int, Hit] = {}
    unverified: set[int] = set()
    failed: set[int] = set()
    all_edges = tuple(range(len(q.edges)))
    exact_ids = sorted(cand.exact, key=tie_key)
    for image_id, graph in _graph_batches(store, exact_ids):
        if graph is None or time.perf_counter() >= deadline:
            if graph is not None:
                flag("time_budget")
            unverified.add(image_id)
            continue
        budget = Budget(limits.max_steps, deadline)
        outcome = find_exact(q, graph, COMPAT, budget)
        if outcome.status == "exact":
            exact_hits[image_id] = Hit(image_id, "exact", 0.0, dict(outcome.mapping or {}), all_edges)
        elif outcome.status == "none":
            failed.add(image_id)
        else:
            flag(budget.reason)
            unverified.add(image_id)
    unexamined = len(unverified)
    verification_ms = (time.perf_counter() - t_verify) * 1000

    # 2. Score the rest.
    t_score = time.perf_counter()
    near_pool = _near_pool(cand, measure) - set(exact_hits)
    need_norms = set(near_pool) | set(exact_hits)
    norms = store.norm_sq(need_norms) if measure == "objects" else {}

    def cheap_score(image_id: int) -> float:
        if measure == "objects":
            return cosine_from_stats(q, cand.labels.get(image_id, {}), norms.get(image_id, 0), COMPAT)
        return relation_overlap(q, cand.features.get(image_id, {}), COMPAT)

    hits: dict[int, Hit] = dict(exact_hits)
    if measure != "edit":
        for image_id in exact_hits:
            hits[image_id] = replace(hits[image_id], score=cheap_score(image_id))
        for image_id in near_pool:
            score = cheap_score(image_id)
            if score > 0:
                hits[image_id] = Hit(image_id, "unverified" if image_id in unverified else "near", score, {}, ())
        near_count = len(hits) - len(exact_hits)
    else:
        near_count = len(near_pool)
        for image_id in near_pool & unverified:
            lb = lower_bound(q, cand.labels.get(image_id, {}), cand.features.get(image_id, {}), COMPAT)
            hits[image_id] = Hit(image_id, "unverified", float(lb), {}, (), bound=True)
        unexamined += _score_edit_near(
            store, q, cand, limits, deadline, hits, near_pool - unverified,
            slots=offset + limit - len(exact_hits), flag=flag,
        )

    # 3. Rank and page.
    def sort_key(h: Hit):
        score = h.score if measure == "edit" else -h.score
        return (0 if h.status == "exact" else 1, score, tie_key(h.image_id))

    ranked = sorted(hits.values(), key=sort_key)
    page = ranked[offset:offset + limit]
    missing = [h.image_id for h in page if h.status != "exact" and not h.mapping]
    if missing:
        graphs = store.load_graphs(missing)
        for i, h in enumerate(page):
            if h.image_id in missing and h.image_id in graphs:
                res = edit_cost(q, graphs[h.image_id], COMPAT, Budget(limits.max_steps))
                page[i] = replace(h, mapping=res.mapping, satisfied=res.satisfied)
    scoring_ms = (time.perf_counter() - t_score) * 1000

    metrics = Metrics(
        candidates=len(cand.exact | set(cand.labels) | set(cand.features)),
        exact_count=len(exact_hits),
        near_count=near_count,
        retrieval_ms=retrieval_ms,
        verification_ms=verification_ms,
        scoring_ms=scoring_ms,
        total_ms=_ms(t_start),
    )
    return SearchResult(page, metrics, incomplete, unexamined)


def _near_pool(cand: Candidates, measure: Measure) -> set[int]:
    if measure == "objects":
        return set(cand.labels)
    if measure == "overlap":
        return set(cand.features)
    return set(cand.labels)  # every edit-cost near candidate has a compatible label


def _score_edit_near(
    store: IndexStore,
    q: QueryGraph,
    cand: Candidates,
    limits: Limits,
    deadline: float,
    hits: dict[int, Hit],
    pool: set[int],
    slots: int,
    flag,
) -> int:
    """Score near candidates by edit cost in (lower bound, tie) order; returns unexamined count."""
    if slots <= 0 or not pool:
        return 0
    order = sorted(
        (
            lower_bound(q, cand.labels.get(i, {}), cand.features.get(i, {}), COMPAT),
            tie_key(i),
            i,
        )
        for i in pool
    )
    best: list[tuple[float, int]] = sorted(
        (h.score, tie_key(h.image_id)) for h in hits.values() if h.status == "unverified"
    )
    scored = 0
    position = 0
    graph_cache: dict[int, SceneGraph | None] = {}
    while position < len(order):
        lb, tie, image_id = order[position]
        if len(best) >= slots and (lb, tie) > best[slots - 1]:
            return 0  # no later candidate can enter the page: the search is complete
        if scored >= limits.max_near_scored:
            flag("candidate_cap")
            return len(order) - position
        if time.perf_counter() >= deadline:
            flag("time_budget")
            return len(order) - position
        if image_id not in graph_cache:
            batch = [o[2] for o in order[position:position + GRAPH_CHUNK]]
            graph_cache = dict(_graph_batches(store, batch))
        graph = graph_cache[image_id]
        position += 1
        if graph is None:
            continue
        budget = Budget(limits.max_steps, deadline)
        res: CostResult = edit_cost(q, graph, COMPAT, budget)
        scored += 1
        if not res.complete:
            flag(budget.reason)
        hits[image_id] = Hit(image_id, "near", float(res.cost), res.mapping, res.satisfied)
        bisect.insort(best, (float(res.cost), tie))
    return 0
