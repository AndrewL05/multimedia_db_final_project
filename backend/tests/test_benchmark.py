import json
from pathlib import Path

import pytest

from mmdb.eval.benchmark import compare_with_full_scan, full_scan
from mmdb.normalize import normalize_query
from mmdb.ranking import Limits, search
from mmdb.validate import parse_query
from tests.helpers import Q

DRIVE = Q({"p": "person", "c": "car", "r": "road"}, [("p", "in", "c"), ("c", "on", "r")])
QUERIES = Path(__file__).parent.parent / "mmdb" / "eval" / "queries.json"


@pytest.mark.parametrize("measure", ["objects", "overlap", "edit"])
def test_full_scan_agrees_with_indexed_search(store, measure):
    exact, near = full_scan(store, DRIVE, measure, top=10)
    assert exact == {1, 3, 5}
    report = compare_with_full_scan(store, DRIVE, measure, top=10)
    assert report["exact_equal"] and report["near_equal"]


def test_full_scan_near_scores_ordered(store):
    _, near = full_scan(store, DRIVE, "edit", top=10)
    assert near == sorted(near) and near[0] == 1
    _, near = full_scan(store, DRIVE, "overlap", top=10)
    assert near == sorted(near, reverse=True)


def test_queries_file_has_ten_valid_queries():
    items = json.loads(QUERIES.read_text(encoding="utf-8"))
    assert len(items) == 10 and len({i["id"] for i in items}) == 10
    for item in items:
        parse_query(item["query"])


def test_full_scan_detects_a_wrong_index(store, monkeypatch):
    monkeypatch.setattr(type(store), "exact_candidates", lambda self, q: {1})
    report = compare_with_full_scan(store, DRIVE, "overlap", top=10)
    assert not report["exact_equal"]
