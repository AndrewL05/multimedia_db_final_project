from mmdb.graph import SceneRelation
from tests.helpers import Q

DRIVE = Q({"p": "person", "c": "car", "r": "road"}, [("p", "in", "c"), ("c", "on", "r")])


def test_exact_candidates_include_false_candidate_and_specific_labels(store):
    assert store.exact_candidates(DRIVE) == {1, 3, 4, 5}


def test_exact_candidates_empty_for_unknown_feature(store):
    q = Q({"p": "person", "u": "unicorn"}, [("p", "in", "u")])
    assert store.exact_candidates(q) == set()


def test_vocab_prefix_most_frequent_first(store):
    labels = store.vocab("label", "ca")
    assert labels[0] == "car"
    assert store.vocab("predicate", "sitting") == ["sitting in"]
    assert store.vocab("label", "") != []


def test_known(store):
    assert store.known("label", "car")
    assert not store.known("label", "unicorn")
    assert store.known("predicate", "on")
    assert not store.known("predicate", "flies over")


def test_label_rows(store):
    rows = set(store.label_rows({"tree"}))
    assert rows == {(3, "tree", 1)}


def test_feature_rows_each_once_with_expansion(store):
    rows = list(store.feature_rows(DRIVE))
    assert len(rows) == len(set(rows))
    assert (5, ("man", "sitting in", "car"), 1) in rows
    assert (1, ("person", "in", "car"), 1) in rows
    assert not any(f == ("person", "next to", "car") for _, f, _ in rows)


def test_norm_sq(store):
    assert store.norm_sq([1, 4]) == {1: 3, 4: 6}  # slide 9 has two cars: 1 + 4 + 1


def test_load_graphs_keeps_direction(store):
    g = store.load_graphs([1, 4])
    assert SceneRelation(g[1].objects[0].id, "in", g[1].objects[1].id) in g[1].relations
    assert len(g[4].objects) == 4


def test_image_meta_and_ids_and_stats(store):
    meta = store.image_meta([1])[1]
    assert meta["url"] == "https://example.test/1.jpg" and meta["width"] == 500
    assert store.all_image_ids() == [1, 2, 3, 4, 5]
    assert store.stats()["images"] == 5


def test_large_id_lists_are_chunked(store):
    assert store.norm_sq(list(range(1, 3000)))[1] == 3


def test_release_closes_this_threads_connection(store):
    store.known("label", "car")
    first = store.con
    store.release()
    assert first not in store._all
    assert store.con is not first
    store.release()
    store.release() 


def test_api_requests_do_not_accumulate_connections(db_path):
    from mmdb.api import create_app

    app = create_app(str(db_path))
    client = app.test_client()
    for _ in range(5):
        assert client.get("/api/stats").status_code == 200
    store = app.view_functions["stats"].__closure__[0].cell_contents
    assert len(store._all) == 0
