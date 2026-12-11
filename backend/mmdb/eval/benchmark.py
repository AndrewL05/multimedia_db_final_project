"""Offline evaluation: full-scan baseline check and per-query latency measurements."""
from __future__ import annotations

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path

from ..budget import Budget
from ..graph import QueryGraph
from ..index import IndexStore
from ..matching.edit_cost import edit_cost
from ..matching.exact import find_exact
from ..normalize import COMPAT, normalize_query
from ..ranking import Limits, search
from ..scoring.object_counts import cosine
from ..scoring.overlap import relation_overlap, scene_features
from ..validate import parse_query

QUERIES = Path(__file__).with_name("queries.json")
UNLIMITED = Limits(max_near_scored=10**9, max_steps=10**12, time_budget_s=10**6)
SCAN_CHUNK = 500


def full_scan(store: IndexStore, q: QueryGraph, measure: str, top: int = 10) -> tuple[set[int], list[float]]:
    """No index, no limits: examine every image. Returns exact ids and the best near scores."""
    exact: set[int] = set()
    near: list[float] = []
    ids = store.all_image_ids()
    for start in range(0, len(ids), SCAN_CHUNK):
        for image_id, g in store.load_graphs(ids[start:start + SCAN_CHUNK]).items():
            if find_exact(q, g, COMPAT, Budget(10**12)).status == "exact":
                exact.add(image_id)
                continue
            if measure == "objects":
                score = cosine(q, Counter(o.label for o in g.objects), COMPAT)
                if score > 0:
                    near.append(score)
            elif measure == "overlap":
                score = relation_overlap(q, scene_features(g), COMPAT)
                if score > 0:
                    near.append(score)
            else:
                if any(COMPAT.label_ok(v.label, o.label) for v in q.vertices for o in g.objects):
                    near.append(float(edit_cost(q, g, COMPAT, Budget(10**12)).cost))
    near.sort(reverse=measure != "edit")
    return exact, near[:top]


def compare_with_full_scan(store: IndexStore, q: QueryGraph, measure: str, top: int = 10) -> dict:
    exact, near = full_scan(store, q, measure, top)
    result = search(store, q, measure, UNLIMITED, limit=len(exact) + top)
    indexed_exact = {h.image_id for h in result.results if h.status == "exact"}
    indexed_near = [h.score for h in result.results if h.status != "exact"][:top]
    near_equal = len(near) == len(indexed_near) and all(
        abs(a - b) < 1e-9 for a, b in zip(near, indexed_near)
    )
    return {
        "exact_equal": exact == indexed_exact,
        "near_equal": near_equal,
        "scan_exact": len(exact),
        "index_exact": len(indexed_exact),
        "scan_near": near,
        "index_near": indexed_near,
    }


def _queries() -> list[dict]:
    return json.loads(QUERIES.read_text(encoding="utf-8"))


def verify(store: IndexStore) -> bool:
    ok = True
    for item in _queries():
        q = normalize_query(parse_query(item["query"]))
        for measure in ("objects", "overlap", "edit"):
            r = compare_with_full_scan(store, q, measure)
            status = "exact sets equal" if r["exact_equal"] else "EXACT SETS DIFFER"
            top = "top near equal" if r["near_equal"] else "TOP NEAR DIFFERS"
            print(f"{item['id']} {measure:8s} {status} ({r['scan_exact']} exact), {top}", flush=True)
            if not (r["exact_equal"] and r["near_equal"]):
                ok = False
                print("   scan :", r["scan_near"], "\n   index:", r["index_near"])
    return ok


def measure_latency(store: IndexStore, runs: int = 3) -> list[dict]:
    rows = []
    for item in _queries():
        q = normalize_query(parse_query(item["query"]))
        for measure in ("objects", "overlap", "edit"):
            totals, last = [], None
            for _ in range(runs):
                last = search(store, q, measure)
                totals.append(last.metrics.total_ms)
            m = last.metrics
            rows.append({
                "id": item["id"], "text": item["text"], "measure": measure,
                "candidates": m.candidates, "exact": m.exact_count, "near": m.near_count,
                "retrieval_ms": round(m.retrieval_ms, 1), "verification_ms": round(m.verification_ms, 1),
                "scoring_ms": round(m.scoring_ms, 1), "first_total_ms": round(totals[0], 1),
                "median_total_ms": round(statistics.median(totals), 1),
                "incomplete": last.incomplete, "unexamined": last.unexamined,
            })
            print(rows[-1], flush=True)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--verify", action="store_true", help="compare with a full scan (slow)")
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--out", help="write latency rows as JSON")
    a = ap.parse_args()
    store = IndexStore(a.db)
    if a.verify:
        raise SystemExit(0 if verify(store) else 1)
    rows = measure_latency(store, a.runs)
    if a.out:
        Path(a.out).write_text(json.dumps(rows, indent=1), encoding="utf-8")
