"""Maximum assignment of items to capacity-limited slots (augmenting paths)."""
from __future__ import annotations

from typing import Hashable, Mapping, Sequence, TypeVar

K = TypeVar("K", bound=Hashable)


def max_assignment(options: Sequence[Sequence[K]], capacity: Mapping[K, int]) -> int:
    """Largest number of items that can each take one slot from its options.

    options[i] lists the slot keys item i accepts; capacity[k] is how many items slot k holds.
    """
    cap = {k: min(n, len(options)) for k, n in capacity.items() if n > 0}
    holders: dict[K, list[int]] = {k: [] for k in cap}

    def place(i: int, seen: set[K]) -> bool:
        for k in options[i]:
            if k not in cap or k in seen:
                continue
            seen.add(k)
            if len(holders[k]) < cap[k]:
                holders[k].append(i)
                return True
            for j in holders[k]:
                if place(j, seen):
                    holders[k].remove(j)
                    holders[k].append(i)
                    return True
        return False

    return sum(place(i, set()) for i in range(len(options)))
