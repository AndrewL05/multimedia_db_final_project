import pytest

from mmdb.candidates import retrieve
from mmdb.matching.edit_cost import edit_cost, lower_bound
from mmdb.normalize import COMPAT
from mmdb.ranking import Limits, search, tie_key
from mmdb.scoring.object_counts import cosine, cosine_from_stats
from tests.helpers import Q

DRIVE = Q({"p": "person", "c": "car", "r": "road"}, [("p", "in", "c"), ("c", "on", "r")])
MEASURES = ["objects", "overlap", "edit"]


def by_id(result):
    return {h.image_id: h for h in result.results}


@pytest.mark.parametrize("measure", MEASURES)
def test_exact_set_is_same_and_first(store, measure):
    r = search(store, DRIVE, measure)
    exact = [h.image_id for h in r.results if h.status == "exact"]
    assert set(exact) == {1, 3, 5}
    assert [h.status for h in r.results[:3]] == ["exact"] * 3
    assert r.incomplete == [] and r.unexamined == 0
    assert r.metrics.exact_count == 3


def test_false_candidate_is_near_with_overlap_one_and_edit_one(store):
    assert by_id(search(store, DRIVE, "overlap"))[4].status == "near"
    assert by_id(search(store, DRIVE, "overlap"))[4].score == 1.0
    assert by_id(search(store, DRIVE, "edit"))[4].score == 1


def test_beside_scene_is_near_with_edit_one(store):
    h = by_id(search(store, DRIVE, "edit"))[2]
    assert h.status == "near" and h.score == 1


def test_exact_hits_carry_mapping_and_all_edges(store):
    h = by_id(search(store, DRIVE, "objects"))[1]
    assert set(h.mapping) == {"p", "c", "r"} and h.satisfied == (0, 1)


def test_near_hit_on_page_has_mapping_for_every_measure(store):
    for measure in MEASURES:
        h = by_id(search(store, DRIVE, measure))[4]
        assert len(h.mapping) == 3 and len(h.satisfied) == 1


def test_edit_scores_order_ascending_within_near(store):
    near = [h.score for h in search(store, DRIVE, "edit").results if h.status != "exact"]
    assert near == sorted(near)


def test_cosine_from_stats_equals_cosine(store):
    qs = [DRIVE, Q({"p": "person", "c": "car"}, [("p", "in", "c")])]
    for q in qs:
        for measure in ("objects",):
            cand = retrieve(store, q, measure)
        graphs = store.load_graphs(store.all_image_ids())
        norms = store.norm_sq(store.all_image_ids())
        for i, g in graphs.items():
            counts: dict[str, int] = {}
            for o in g.objects:
                counts[o.label] = counts.get(o.label, 0) + 1
            assert cosine_from_stats(q, cand.labels.get(i, {}), norms[i], COMPAT) == pytest.approx(
                cosine(q, counts, COMPAT)
            )


def test_lower_bound_never_exceeds_edit_cost(store):
    q = Q({"p": "person", "c": "car", "t": "tree"}, [("p", "in", "c"), ("c", "next to", "t")])
    for query in (DRIVE, q):
        cand = retrieve(store, query, "edit")
        for i, g in store.load_graphs(store.all_image_ids()).items():
            lb = lower_bound(query, cand.labels.get(i, {}), cand.features.get(i, {}), COMPAT)
            assert lb <= edit_cost(query, g, COMPAT).cost


@pytest.mark.parametrize("measure", MEASURES)
def test_two_runs_identical(store, measure):
    a = [(h.image_id, h.status, h.score) for h in search(store, DRIVE, measure).results]
    b = [(h.image_id, h.status, h.score) for h in search(store, DRIVE, measure).results]
    assert a == b


def test_tie_key_is_stable_and_spread():
    assert tie_key(7) == tie_key(7)
    assert len({tie_key(i) for i in range(100)}) == 100


@pytest.mark.parametrize("measure", MEASURES)
def test_zero_time_budget_reports_unverified(store, measure):
    r = search(store, DRIVE, measure, Limits(time_budget_s=0))
    assert "time_budget" in r.incomplete
    assert not any(h.status == "exact" for h in r.results)
    assert {h.image_id for h in r.results if h.status == "unverified"} == {1, 3, 4, 5}


def test_candidate_cap_reported_for_edit(store):
    r = search(store, DRIVE, "edit", Limits(max_near_scored=0))
    assert "candidate_cap" in r.incomplete and r.unexamined > 0


def test_pagination_slices_the_same_order(store):
    full = [h.image_id for h in search(store, DRIVE, "overlap", limit=24).results]
    page = [h.image_id for h in search(store, DRIVE, "overlap", offset=2, limit=2).results]
    assert page == full[2:4]


def test_edit_early_stop_matches_exhaustive_ranking(store):
    q = Q({"p": "person", "t": "tree", "c": "car"}, [("p", "next to", "t"), ("t", "on", "c")])
    full = [(h.image_id, h.score) for h in search(store, q, "edit", limit=24).results]
    for k in range(1, len(full) + 1):
        top = [(h.image_id, h.score) for h in search(store, q, "edit", limit=k).results]
        assert top == full[:k]
