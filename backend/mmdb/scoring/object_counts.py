"""Object-count similarity: cosine between label counts, ignoring relationships."""
from __future__ import annotations

import math
from collections import Counter
from typing import Mapping, Sequence

from ..graph import EXACT_COMPAT, Compat, QueryGraph


def fold_labels(
    query_labels: Sequence[str],
    scene_counts: Mapping[str, int],
    compat: Compat = EXACT_COMPAT,
) -> dict[str, int]:
    """Count each scene label under the query label that accepts it.

    A scene label equal to a query label stays. Otherwise it joins the first query label
    (in sorted order) that accepts it, and otherwise it stays as itself.
    """
    wanted = set(query_labels)
    folded: Counter[str] = Counter()
    for label, n in scene_counts.items():
        if label in wanted:
            target = label
        else:
            target = next((q for q in sorted(wanted) if compat.label_ok(q, label)), label)
        folded[target] += n
    return dict(folded)


def cosine(
    q: QueryGraph,
    scene_counts: Mapping[str, int],
    compat: Compat = EXACT_COMPAT,
) -> float:
    query = Counter(v.label for v in q.vertices)
    scene = fold_labels(list(query), scene_counts, compat)
    dot = sum(n * scene.get(label, 0) for label, n in query.items())
    norm = math.sqrt(sum(n * n for n in query.values())) * math.sqrt(
        sum(n * n for n in scene.values())
    )
    return dot / norm if norm else 0.0


def cosine_from_stats(
    q: QueryGraph,
    matched_counts: Mapping[str, int],
    norm_sq: int,
    compat: Compat = EXACT_COMPAT,
) -> float:
    """Same value as cosine(), without loading the photo's unrelated labels.

    matched_counts holds only the photo labels that equal or are accepted by a query label;
    norm_sq is the sum of squared counts over all the photo's labels.
    """
    query = Counter(v.label for v in q.vertices)
    folded = fold_labels(list(query), matched_counts, compat)
    scene_sq = norm_sq - sum(n * n for n in matched_counts.values()) + sum(n * n for n in folded.values())
    dot = sum(n * folded.get(label, 0) for label, n in query.items())
    norm = math.sqrt(sum(n * n for n in query.values())) * math.sqrt(scene_sq)
    return dot / norm if norm else 0.0
