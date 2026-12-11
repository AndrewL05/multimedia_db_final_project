import pytest

from mmdb.api import create_app

DRIVE = {
    "vertices": [
        {"var": "p", "label": "person"},
        {"var": "c", "label": "car"},
        {"var": "r", "label": "road"},
    ],
    "edges": [
        {"src": "p", "predicate": "in", "dst": "c"},
        {"src": "c", "predicate": "on", "dst": "r"},
    ],
}
LOOSE = {
    "vertices": [
        {"var": "p", "label": "Person"},
        {"var": "c", "label": " a Cars "},
        {"var": "r", "label": "ROAD"},
    ],
    "edges": [
        {"src": "p", "predicate": " Inside ", "dst": "c"},
        {"src": "c", "predicate": "On", "dst": "r"},
    ],
}


@pytest.fixture()
def client(db_path):
    app = create_app(str(db_path))
    return app.test_client()


def post(client, path, body):
    return client.post(path, json=body)


def ids(resp, status=None):
    return [r["image_id"] for r in resp.json["results"] if status in (None, r["status"])]


def test_search_returns_exact_first_with_matches(client):
    resp = post(client, "/api/search", {"query": DRIVE, "measure": "edit"})
    assert resp.status_code == 200
    body = resp.json
    assert set(ids(resp, "exact")) == {1, 3, 5}
    statuses = [r["status"] for r in body["results"]]
    assert statuses == sorted(statuses, key=lambda s: s != "exact")
    first = body["results"][0]
    assert {"image_id", "url", "width", "height", "available", "status", "score", "satisfied"} <= set(first)
    assert {m["var"] for m in first["matches"]} == {"p", "c", "r"}
    assert all(len(m["box"]) == 4 for m in first["matches"])
    assert set(body["metrics"]) >= {"candidates", "exact_count", "total_ms"}
    assert body["incomplete"] == [] and body["unexamined"] == 0 and body["warnings"] == []


def test_loose_words_behave_like_normal_words(client):
    a = post(client, "/api/search", {"query": DRIVE})
    b = post(client, "/api/search", {"query": LOOSE})
    assert b.status_code == 200
    assert ids(a) == ids(b)


@pytest.mark.parametrize("measure", ["objects", "overlap", "edit"])
def test_every_measure_works(client, measure):
    resp = post(client, "/api/search", {"query": DRIVE, "measure": measure})
    assert resp.status_code == 200
    assert set(ids(resp, "exact")) == {1, 3, 5}


def test_paging(client):
    full = ids(post(client, "/api/search", {"query": DRIVE, "limit": 50}))
    page = ids(post(client, "/api/search", {"query": DRIVE, "offset": 1, "limit": 2}))
    assert page == full[1:3]


def test_unknown_label_gives_warning_not_error(client):
    q = {
        "vertices": [{"var": "u", "label": "unicorn"}, {"var": "c", "label": "car"}],
        "edges": [{"src": "u", "predicate": "in", "dst": "c"}],
    }
    resp = post(client, "/api/search", {"query": q})
    assert resp.status_code == 200
    assert resp.json["results"] == []
    assert any("unicorn" in w for w in resp.json["warnings"])


def test_unknown_predicate_gives_warning(client):
    q = {
        "vertices": [{"var": "p", "label": "person"}, {"var": "c", "label": "car"}],
        "edges": [{"src": "p", "predicate": "levitating over", "dst": "c"}],
    }
    resp = post(client, "/api/search", {"query": q})
    assert resp.status_code == 200
    assert resp.json["results"] == []
    assert any("levitating over" in w for w in resp.json["warnings"])


def test_rows_that_become_identical_after_normalising_are_rejected(client):
    q = {
        "vertices": [{"var": "p", "label": "person"}, {"var": "c", "label": "car"}],
        "edges": [
            {"src": "p", "predicate": "inside", "dst": "c"},
            {"src": "p", "predicate": "in", "dst": "c"},
        ],
    }
    resp = post(client, "/api/search", {"query": q})
    assert resp.status_code == 400
    assert resp.json["error"]["code"] == "duplicate_edge"


def test_label_that_normalises_to_blank_is_rejected(client):
    q = {
        "vertices": [{"var": "p", "label": "person"}, {"var": "c", "label": "the"}],
        "edges": [{"src": "p", "predicate": "in", "dst": "c"}],
    }
    assert post(client, "/api/search", {"query": q}).status_code == 400


@pytest.mark.parametrize("body", [
    {},
    {"query": DRIVE, "measure": "magic"},
    {"query": DRIVE, "measure": 3},
    {"query": DRIVE, "limit": 1000},
    {"query": DRIVE, "limit": "ten"},
    {"query": DRIVE, "limit": 0},
    {"query": DRIVE, "limit": True},
    {"query": DRIVE, "offset": -1},
    {"query": DRIVE, "offset": 1.5},
    {"query": "person in car"},
    {"query": {"vertices": [], "edges": []}},
    {"query": {"vertices": "x", "edges": 3}},
    {"query": {"vertices": [{"var": "a"}], "edges": [{}]}},
])
def test_bad_bodies_give_400(client, body):
    resp = post(client, "/api/search", body)
    assert resp.status_code == 400
    assert set(resp.json["error"]) == {"code", "message"}


def test_non_json_and_list_bodies_give_400(client):
    assert client.post("/api/search", data="not json", content_type="text/plain").status_code == 400
    assert client.post("/api/search", data="{broken", content_type="application/json").status_code == 400
    assert client.post("/api/search", json=[1, 2]).status_code == 400
    assert client.post("/api/compare", json=[1, 2]).status_code == 400


def test_huge_lists_give_400(client):
    q = {"vertices": [{"var": str(i), "label": "car"} for i in range(5000)], "edges": [{}] * 5000}
    assert post(client, "/api/search", {"query": q}).status_code == 400


def test_compare_returns_three_measures(client):
    resp = post(client, "/api/compare", {"query": DRIVE, "limit": 10})
    assert resp.status_code == 200
    assert set(resp.json) == {"objects", "overlap", "edit"}
    for part in resp.json.values():
        assert set(ids(type("R", (), {"json": part}), "exact")) == {1, 3, 5}
        assert "metrics" in part


def test_compare_limit_checked(client):
    assert post(client, "/api/compare", {"query": DRIVE, "limit": 51}).status_code == 400
    assert post(client, "/api/compare", {"limit": 5}).status_code == 400


def test_vocab(client):
    resp = client.get("/api/vocab?kind=label&q=ca")
    assert resp.status_code == 200
    assert resp.json["terms"][0] == "car"
    assert "in" in client.get("/api/vocab?kind=predicate&q=i").json["terms"]


@pytest.mark.parametrize("url", [
    "/api/vocab?kind=label&q=%25",
    "/api/vocab?kind=label&q=_",
    "/api/vocab?kind=label",
    "/api/vocab?kind=predicate&q=!",
])
def test_vocab_odd_input_is_ok(client, url):
    assert client.get(url).status_code == 200


def test_vocab_bad_kind(client):
    assert client.get("/api/vocab?kind=nope&q=a").status_code == 400
    assert client.get("/api/vocab").status_code == 400


def test_stats(client):
    resp = client.get("/api/stats")
    assert resp.status_code == 200
    assert resp.json["images"] == 5


def test_unknown_api_path_is_json_404(client):
    resp = client.get("/api/nothing")
    assert resp.status_code == 404
    assert resp.json["error"]["code"] == "not_found"
    assert client.get("/api/search").status_code == 405


def test_serves_static_build(db_path, tmp_path):
    (tmp_path / "index.html").write_text("<html>app</html>", encoding="utf-8")
    (tmp_path / "a.js").write_text("1", encoding="utf-8")
    c = create_app(str(db_path), static_dir=str(tmp_path)).test_client()
    assert b"app" in c.get("/").data
    assert c.get("/a.js").data == b"1"
    assert b"app" in c.get("/some/route").data
    assert c.get("/api/nothing").status_code == 404
