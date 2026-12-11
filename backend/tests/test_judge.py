import json

import pytest

from mmdb.eval.judge import make, pool, precision_at_10, ranked_by_measure, score_tables
from mmdb.normalize import normalize_query
from mmdb.ranking import tie_key
from mmdb.validate import parse_query

from .helpers import Q

DRIVE = Q({"p": "person", "c": "car", "r": "road"}, [("p", "in", "c"), ("c", "on", "r")])


def test_pool_removes_duplicates_and_is_repeatable():
    runs = {"objects": [3, 1, 2], "overlap": [2, 4], "edit": [1, 5]}
    a = pool(runs)
    assert sorted(a) == [1, 2, 3, 4, 5]
    assert a == pool(runs)
    assert a == pool({"edit": [1, 5], "overlap": [2, 4], "objects": [3, 1, 2]})


def test_pool_hides_which_measure_found_what():
    runs = {"objects": [1, 2, 3, 4, 5], "overlap": [], "edit": []}
    assert pool(runs) != [1, 2, 3, 4, 5] or pool(runs, seed=7) != [1, 2, 3, 4, 5]


def test_precision_counts_relevant_over_ten_even_when_fewer_returned():
    ranked = [1, 2, 3, 4]
    judged = {1: True, 2: True, 3: True, 4: False}
    assert precision_at_10(ranked, judged) == pytest.approx(0.3)


def test_precision_only_looks_at_first_ten():
    ranked = list(range(1, 13))
    judged = {i: i <= 10 for i in ranked}
    judged[11] = True
    assert precision_at_10(ranked, judged) == 1.0


def test_unjudged_image_raises():
    with pytest.raises(KeyError):
        precision_at_10([1, 2], {1: True})


def test_by_measure_alone_does_not_group_exact_first(store):
    ranked = ranked_by_measure(store, DRIVE, "overlap")
    # images 1, 3, 4, 5 all score 1.0; ordering among them is the tie key alone
    assert ranked == sorted([1, 3, 4, 5], key=tie_key) + [2]


def test_by_measure_covers_all_measures(store):
    for measure in ("objects", "overlap", "edit"):
        ranked = ranked_by_measure(store, DRIVE, measure)
        assert set(ranked) >= {1, 3, 5}
        assert len(ranked) == len(set(ranked))


def test_by_measure_edit_puts_cost_zero_first(store):
    ranked = ranked_by_measure(store, DRIVE, "edit")
    assert set(ranked[:3]) == {1, 3, 5}


def test_score_tables_report_both_views_and_annotation_exactness():
    runs = {"q01": {
        "text": "t",
        "served": {"objects": [1, 2], "overlap": [1, 2], "edit": [1, 2]},
        "alone": {"objects": [2, 1], "overlap": [2, 1], "edit": [1, 2]},
        "annotation_exact": [1],
    }}
    judged = {"q01": {1: True, 2: False}}
    rows = score_tables(runs, judged)
    row = {(r["query"], r["measure"]): r for r in rows}[("q01", "edit")]
    assert row["served"] == pytest.approx(0.1)
    assert row["alone"] == pytest.approx(0.1)
    assert row["exact_in_served"] == 1
    assert row["exact_in_alone"] == 1


def test_score_tables_reject_missing_judgments():
    runs = {"q01": {"text": "t", "served": {"objects": [1], "overlap": [1], "edit": [1]},
                    "alone": {"objects": [1], "overlap": [1], "edit": [1]}, "annotation_exact": []}}
    with pytest.raises(KeyError):
        score_tables(runs, {"q01": {}})


def test_make_writes_blind_page_and_runs(store, tmp_path, monkeypatch):
    query = {"id": "q01", "text": "person in car, car on road", "query": {
        "vertices": [{"var": "p", "label": "person"}, {"var": "c", "label": "car"}, {"var": "r", "label": "road"}],
        "edges": [{"src": "p", "predicate": "in", "dst": "c"}, {"src": "c", "predicate": "on", "dst": "r"}]}}
    monkeypatch.setattr("mmdb.eval.judge._queries", lambda: [query])
    make(store, tmp_path)
    page = (tmp_path / "judge.html").read_text(encoding="utf-8")
    runs = json.loads((tmp_path / "runs.json").read_text(encoding="utf-8"))
    assert "person in car, car on road" in page
    for hidden in ("exact", "near", "unverified", "overlap", "edit cost", "score"):
        assert hidden not in page.lower().replace("not relevant", "")
    assert set(runs["q01"]["served"]) == {"objects", "overlap", "edit"}
    assert set(runs["q01"]["annotation_exact"]) == {1, 3, 5}
    assert normalize_query(parse_query(query["query"]))
