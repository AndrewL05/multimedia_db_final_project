from collections import Counter

from mmdb.graph import Compat
from mmdb.matching.exact import find_exact
from mmdb.scoring.overlap import relation_overlap, scene_features
from tests.helpers import Q, S

PERSON_ACCEPTS_MAN = Compat(
    lambda q, s: q == s or (q == "person" and s == "man"), lambda q, s: q == s
)
TWO_IN_CARS = Q(
    {"a": "person", "b": "person", "x": "car", "y": "car"},
    [("a", "in", "x"), ("b", "in", "y")],
)


def test_scene_features_counts_label_triples():
    s = S({1: "person", 2: "car", 3: "person"}, [(1, "in", 2), (3, "in", 2)])
    assert scene_features(s) == Counter({("person", "in", "car"): 2})


def test_one_feature_covers_half_of_two_edges():
    assert relation_overlap(TWO_IN_CARS, {("person", "in", "car"): 1}) == 0.5


def test_two_features_cover_both_edges():
    assert relation_overlap(TWO_IN_CARS, {("person", "in", "car"): 2}) == 1.0


def test_slide9_scene_scores_full_overlap_but_has_no_exact_match():
    q = Q({"p": "person", "c": "car", "r": "road"}, [("p", "in", "c"), ("c", "on", "r")])
    s = S({1: "person", 2: "car", 3: "car", 4: "road"}, [(1, "in", 2), (3, "on", 4)])
    assert relation_overlap(q, scene_features(s)) == 1.0
    assert find_exact(q, s).status == "none"


def test_reversed_feature_scores_zero():
    q = Q({"p": "person", "c": "car"}, [("p", "in", "c")])
    assert relation_overlap(q, {("car", "in", "person"): 1}) == 0.0


def test_general_query_edge_and_specific_edge_share_one_man():
    q = Q({"a": "person", "b": "man", "c": "car"}, [("a", "in", "c"), ("b", "in", "c")])
    assert relation_overlap(q, {("man", "in", "car"): 1}, PERSON_ACCEPTS_MAN) == 0.5


def test_specific_edge_must_take_the_specific_feature():
    q = Q({"a": "person", "b": "man", "c": "car"}, [("a", "in", "c"), ("b", "in", "c")])
    features = {("man", "in", "car"): 1, ("woman", "in", "car"): 1}
    compat = Compat(
        lambda q, s: q == s or (q == "person" and s in ("man", "woman")), lambda q, s: q == s
    )
    assert relation_overlap(q, features, compat) == 1.0


def test_empty_features_score_zero():
    q = Q({"p": "person", "c": "car"}, [("p", "in", "c")])
    assert relation_overlap(q, {}) == 0.0
