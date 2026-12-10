"""Merge duplicate annotations of the same object within one photo."""
from __future__ import annotations

from dataclasses import dataclass

Box = tuple[int, int, int, int]  # x, y, w, h


@dataclass(frozen=True)
class RawObject:
    id: int
    label: str  # normalised
    original_label: str
    synset: str | None
    box: Box


@dataclass(frozen=True)
class Merge:
    original_id: int
    canonical_id: int
    iou: float
    reason: str


def iou(a: Box, b: Box) -> float:
    ix = max(0, min(a[0] + a[2], b[0] + b[2]) - max(a[0], b[0]))
    iy = max(0, min(a[1] + a[3], b[1] + b[3]) - max(a[1], b[1]))
    inter = ix * iy
    union = a[2] * a[3] + b[2] * b[3] - inter
    return inter / union if union > 0 else 0.0


def merge_duplicates(
    objects: list[RawObject],
    relations: list[tuple[int, str, int]],
    threshold: float = 0.8,
) -> tuple[list[RawObject], list[Merge], list[tuple[int, str, int]]]:
    """Merge an object into an earlier kept object only if all hold: same label, IoU at or above
    threshold with the kept object itself (so merges never chain), synsets not conflicting,
    and no relationship between the two. Relations are repointed and identical ones collapsed."""
    linked = {frozenset((s, o)) for s, _, o in relations}
    kept: list[RawObject] = []
    merges: list[Merge] = []
    canonical: dict[int, int] = {}
    for o in sorted(objects, key=lambda x: x.id):
        target = None
        for k in kept:
            if k.label != o.label:
                continue
            if k.synset and o.synset and k.synset != o.synset:
                continue
            if frozenset((k.id, o.id)) in linked:
                continue
            value = iou(k.box, o.box)
            if value >= threshold:
                target = (k, value)
                break
        if target is None:
            kept.append(o)
            canonical[o.id] = o.id
        else:
            canonical[o.id] = target[0].id
            merges.append(Merge(o.id, target[0].id, target[1], f"same label, iou>={threshold}"))
    seen: set[tuple[int, str, int]] = set()
    out: list[tuple[int, str, int]] = []
    for s, p, o in relations:
        rel = (canonical.get(s, s), p, canonical.get(o, o))
        if rel not in seen:
            seen.add(rel)
            out.append(rel)
    return kept, merges, out
