from mmdb.budget import Budget
from mmdb.graph import Compat
from mmdb.matching.exact import find_exact
from tests.helpers import Q, S

DRIVE = Q({"p": "person", "c": "car", "r": "road"}, [("p", "in", "c"), ("c", "on", "r")])


def test_slide6_scene1_matches():
    s = S({1: "person", 2: "car", 3: "road"}, [(1, "in", 2), (2, "on", 3)])
    out = find_exact(DRIVE, s)
    assert out.status == "exact" and out.mapping == {"p": 1, "c": 2, "r": 3}


def test_slide6_scene2_beside_is_not_in():
    s = S({1: "person", 2: "car", 3: "road"}, [(1, "next to", 2), (2, "on", 3)])
    out = find_exact(DRIVE, s)
    assert out.status == "none" and out.mapping is None


def test_slide6_scene3_extra_tree_still_matches():
    s = S({1: "person", 2: "car", 3: "road", 4: "tree"}, [(1, "in", 2), (2, "on", 3)])
    assert find_exact(DRIVE, s).status == "exact"


def test_slide9_two_different_cars_rejected():
    s = S({1: "person", 2: "car", 3: "car", 4: "road"}, [(1, "in", 2), (3, "on", 4)])
    assert find_exact(DRIVE, s).status == "none"


def test_slide9_same_car_among_two_cars_found():
    s = S({1: "person", 2: "car", 3: "car", 4: "road"}, [(1, "in", 3), (3, "on", 4)])
    assert find_exact(DRIVE, s).mapping == {"p": 1, "c": 3, "r": 4}


def test_direction_matters():
    q = Q({"p": "person", "c": "car"}, [("p", "in", "c")])
    assert find_exact(q, S({1: "person", 2: "car"}, [(2, "in", 1)])).status == "none"


def test_same_label_variables_need_distinct_objects():
    q = Q({"a": "person", "b": "person", "c": "car"}, [("a", "in", "c"), ("b", "in", "c")])
    assert find_exact(q, S({1: "person", 2: "car"}, [(1, "in", 2)])).status == "none"
    two = S({1: "person", 2: "person", 3: "car"}, [(1, "in", 3), (2, "in", 3)])
    assert find_exact(q, two).status == "exact"


def test_missing_label_is_none_without_search():
    budget = Budget(max_steps=0)
    out = find_exact(DRIVE, S({1: "person", 2: "car"}, [(1, "in", 2)]), budget=budget)
    assert out.status == "none"


def test_compat_general_matches_specific_but_not_back():
    compat = Compat(
        label_ok=lambda q, s: q == s or (q == "person" and s in {"man", "woman"}),
        pred_ok=lambda q, s: q == s,
    )
    scene = S({1: "man", 2: "car"}, [(1, "in", 2)])
    assert find_exact(Q({"p": "person", "c": "car"}, [("p", "in", "c")]), scene, compat).status == "exact"
    scene2 = S({1: "person", 2: "car"}, [(1, "in", 2)])
    assert find_exact(Q({"m": "man", "c": "car"}, [("m", "in", "c")]), scene2, compat).status == "none"


def chain_query(n):
    names = [chr(ord("a") + i) for i in range(n)]
    return Q({v: "w" for v in names}, [(names[i], "x", names[i + 1]) for i in range(n - 1)])


def test_budget_exhaustion_is_interrupted_not_none():
    s = S({i: "w" for i in range(50)}, [(i, "x", i + 1) for i in range(49)])
    out = find_exact(chain_query(6), s, budget=Budget(max_steps=3))
    assert out.status == "interrupted" and out.mapping is None


def test_same_scene_with_default_budget_is_exact():
    s = S({i: "w" for i in range(50)}, [(i, "x", i + 1) for i in range(49)])
    assert find_exact(chain_query(6), s).status == "exact"


def test_many_identical_objects_without_relations_stops_at_budget():
    s = S({i: "w" for i in range(50)}, [])
    out = find_exact(chain_query(6), s, budget=Budget(max_steps=10_000))
    assert out.status == "none" or out.status == "interrupted"
    assert out.mapping is None


def test_budget_counts_and_stops():
    b = Budget(max_steps=2)
    assert [b.tick(), b.tick(), b.tick(), b.tick()] == [True, True, False, False]


def test_budget_deadline_in_the_past_stops():
    b = Budget(max_steps=1_000_000, deadline=0.0)
    results = [b.tick() for _ in range(200)]
    assert results[-1] is False
