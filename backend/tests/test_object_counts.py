import pytest

from mmdb.graph import Compat
from mmdb.scoring.object_counts import cosine, fold_labels
from tests.helpers import Q

PIC = Q({"p": "person", "c": "car"}, [("p", "in", "c")])

PERSON_GENERAL = Compat(
    label_ok=lambda q, s: q == s or (q == "person" and s in {"man", "woman"}),
    pred_ok=lambda q, s: q == s,
)


def test_identical_counts_score_one():
    assert cosine(PIC, {"person": 1, "car": 1}) == pytest.approx(1.0)


def test_clutter_lowers_score():
    assert cosine(PIC, {"person": 1, "car": 1, "tree": 1}) == pytest.approx(2 / 6**0.5)


def test_empty_scene_scores_zero():
    assert cosine(PIC, {}) == 0.0


def test_no_shared_label_scores_zero():
    assert cosine(PIC, {"dog": 3}) == 0.0


def test_counts_matter():
    two_people = Q({"a": "person", "b": "person", "c": "car"}, [("a", "in", "c"), ("b", "in", "c")])
    assert cosine(two_people, {"person": 2, "car": 1}) == pytest.approx(1.0)
    assert cosine(two_people, {"person": 1, "car": 1}) < 1.0


def test_specific_labels_fold_into_general_query_label():
    folded = fold_labels(["person", "car"], {"man": 1, "woman": 1, "car": 1}, PERSON_GENERAL)
    assert folded == {"person": 2, "car": 1}


def test_query_label_that_equals_scene_label_stays_put():
    folded = fold_labels(["person", "man"], {"man": 1, "woman": 1}, PERSON_GENERAL)
    assert folded == {"man": 1, "person": 1}


def test_unrelated_labels_are_kept_as_themselves():
    folded = fold_labels(["person"], {"tree": 2}, PERSON_GENERAL)
    assert folded == {"tree": 2}


def test_cosine_uses_folding():
    assert cosine(PIC, {"man": 1, "car": 1}, PERSON_GENERAL) == pytest.approx(1.0)
    assert cosine(PIC, {"man": 1, "car": 1}) < 1.0  # strict labels do not fold
