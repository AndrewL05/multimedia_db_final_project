from mmdb.normalize import (
    COMPAT,
    expand_label,
    expand_predicate,
    norm_label,
    norm_predicate,
    normalize_query,
)
from tests.helpers import Q


def test_label_lowercase_and_articles():
    assert norm_label(" a Man ") == "man"
    assert norm_label("The  tall   Tree") == "tall tree"


def test_label_plurals():
    assert norm_label("Cars") == "car"
    assert norm_label("men") == "man"
    assert norm_label("women") == "woman"
    assert norm_label("benches") == "bench"


def test_label_unlisted_word_unchanged():
    assert norm_label("glasses") == "glasses"


def test_predicate_synonyms():
    assert norm_predicate("ON A") == "on"
    assert norm_predicate("on top of") == "on"
    assert norm_predicate("Inside") == "in"
    assert norm_predicate("wears") == "wearing"
    assert norm_predicate("beside") == "next to"
    assert norm_predicate("by") == "next to"


def test_near_is_not_next_to():
    assert norm_predicate("near") == "near"


def test_label_compat_is_one_way():
    assert COMPAT.label_ok("person", "man")
    assert COMPAT.label_ok("person", "person")
    assert not COMPAT.label_ok("man", "person")
    assert not COMPAT.label_ok("person", "car")


def test_predicate_compat_is_one_way():
    assert COMPAT.pred_ok("in", "sitting in")
    assert COMPAT.pred_ok("on", "standing on")
    assert not COMPAT.pred_ok("sitting in", "in")
    assert not COMPAT.pred_ok("in", "driving")


def test_expansions_include_self():
    assert expand_label("person") == frozenset({"person", "man", "woman", "boy", "girl", "people"})
    assert expand_label("car") == frozenset({"car"})
    assert expand_predicate("in") == frozenset({"in", "sitting in"})
    assert expand_predicate("on") == frozenset({"on", "sitting on", "standing on"})


def test_normalize_query_maps_labels_and_predicates():
    q = Q({"p": " A Person", "c": "Cars"}, [("p", "Inside", "c")])
    n = normalize_query(q)
    assert [(v.var, v.label) for v in n.vertices] == [("p", "person"), ("c", "car")]
    assert [(e.src, e.predicate, e.dst) for e in n.edges] == [("p", "in", "c")]
