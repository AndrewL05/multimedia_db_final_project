import pytest

from mmdb.budget import Budget
from mmdb.graph import Compat
from mmdb.matching.edit_cost import edit_cost
from tests.helpers import Q, S

PIC = Q({"p": "person", "c": "car"}, [("p", "in", "c")])


@pytest.mark.parametrize(
    "objects,relations,cost",
    [
        ({1: "person", 2: "car"}, [(1, "in", 2)], 0),
        ({1: "person", 2: "car"}, [(1, "next to", 2)], 1),
        ({1: "person", 2: "car"}, [(2, "in", 1)], 1),
        ({1: "person", 2: "car"}, [], 1),
        ({1: "person", 2: "car", 3: "dog", 4: "tree"}, [(1, "in", 2), (3, "near", 4)], 0),
        ({2: "car"}, [], 2),  # missing person, plus the edge touching it
        ({9: "dog"}, [], 3),  # nothing can be mapped
    ],
)
def test_cost_table(objects, relations, cost):
    r = edit_cost(PIC, S(objects, relations))
    assert (r.cost, r.complete) == (cost, True)


def test_exact_scene_reports_mapping_and_satisfied_edges():
    r = edit_cost(PIC, S({1: "person", 2: "car"}, [(1, "in", 2)]))
    assert r.mapping == {"p": 1, "c": 2} and r.satisfied == (0,)


def test_unsatisfied_edge_is_not_listed_as_satisfied():
    r = edit_cost(PIC, S({1: "person", 2: "car"}, [(2, "in", 1)]))
    assert r.mapping == {"p": 1, "c": 2} and r.satisfied == ()


def test_slide11_ordering():
    q = Q({"a": "A", "b": "B", "c": "C"}, [("a", "r", "b"), ("b", "r", "c")])
    objs = {1: "A", 2: "B", 3: "C"}
    assert edit_cost(q, S(objs, [(2, "r", 3)])).cost == 1
    assert edit_cost(q, S(objs, [])).cost == 2


def test_slide9_costs_one():
    q = Q({"p": "person", "c": "car", "r": "road"}, [("p", "in", "c"), ("c", "on", "r")])
    s = S({1: "person", 2: "car", 3: "car", 4: "road"}, [(1, "in", 2), (3, "on", 4)])
    assert edit_cost(q, s).cost == 1


def test_variables_need_distinct_objects():
    q = Q({"a": "person", "b": "person", "c": "car"}, [("a", "in", "c"), ("b", "in", "c")])
    assert edit_cost(q, S({1: "person", 2: "car"}, [(1, "in", 2)])).cost == 2  # b missing + its edge


def test_general_label_matches_specific():
    compat = Compat(lambda q, s: q == s or (q == "person" and s == "man"), lambda q, s: q == s)
    assert edit_cost(PIC, S({1: "man", 2: "car"}, [(1, "in", 2)]), compat).cost == 0


def test_no_relabelling_incompatible_label_is_missing():
    assert edit_cost(PIC, S({1: "dog", 2: "car"}, [(1, "in", 2)])).cost == 2


def test_interrupted_is_upper_bound():
    r = edit_cost(PIC, S({1: "person", 2: "car"}, [(1, "in", 2)]), budget=Budget(max_steps=0))
    assert r.complete is False and r.cost == 3


def test_unavoidable_missing_edges_finish_without_searching_everything():
    # No "x" relation exists anywhere, so all 5 edges are lost whatever the mapping.
    q = Q({v: "w" for v in "abcdef"}, [(a, "x", b) for a, b in zip("abcde", "bcdef")])
    r = edit_cost(q, S({i: "w" for i in range(50)}, []), budget=Budget(max_steps=1000))
    assert (r.cost, r.complete) == (5, True)


def test_hard_search_stops_at_budget_and_returns_a_valid_bound():
    star = Q({v: "w" for v in "abcdef"}, [("a", "x", b) for b in "bcdef"])
    path = S({i: "w" for i in range(50)}, [(i, "x", i + 1) for i in range(49)])
    r = edit_cost(star, path, budget=Budget(max_steps=1000))
    assert r.complete is False
    assert 4 <= r.cost <= 11
