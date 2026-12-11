import copy

import pytest

from mmdb.validate import QueryError, parse_query

BASE = {
    "vertices": [{"var": "p", "label": "person"}, {"var": "c", "label": "car"}],
    "edges": [{"src": "p", "predicate": "in", "dst": "c"}],
}


def edge(src, predicate, dst):
    return {"src": src, "predicate": predicate, "dst": dst}


def vertex(var, label):
    return {"var": var, "label": label}


def variant(**changes):
    payload = copy.deepcopy(BASE)
    payload.update(changes)
    return payload


def chain(n_vertices):
    vs = [vertex(f"v{i}", "thing") for i in range(n_vertices)]
    es = [edge(f"v{i}", "next to", f"v{i + 1}") for i in range(n_vertices - 1)]
    return {"vertices": vs, "edges": es}


def code_of(payload):
    with pytest.raises(QueryError) as info:
        parse_query(payload)
    return info.value.code


def test_valid_query_parses():
    q = parse_query(BASE)
    assert [(v.var, v.label) for v in q.vertices] == [("p", "person"), ("c", "car")]
    assert [(e.src, e.predicate, e.dst) for e in q.edges] == [("p", "in", "c")]


def test_values_are_stripped():
    q = parse_query(variant(vertices=[vertex(" p ", " person "), vertex("c", "car")],
                            edges=[edge("p", " in ", "c")]))
    assert q.vertices[0].var == "p" and q.vertices[0].label == "person"
    assert q.edges[0].predicate == "in"


def test_no_edges():
    assert code_of(variant(edges=[])) == "no_edges"


def test_too_many_vertices():
    assert code_of(chain(7)) == "too_many_vertices"


def test_six_vertices_accepted():
    assert len(parse_query(chain(6)).vertices) == 6


def test_too_many_edges():
    es = [edge("p", f"rel{i}", "c") for i in range(9)]
    assert code_of(variant(edges=es)) == "too_many_edges"


def test_eight_edges_accepted():
    es = [edge("p", f"rel{i}", "c") for i in range(8)]
    assert len(parse_query(variant(edges=es)).edges) == 8


def test_two_components_not_connected():
    payload = {
        "vertices": [vertex("a", "x"), vertex("b", "y"), vertex("c", "z"), vertex("d", "w")],
        "edges": [edge("a", "on", "b"), edge("c", "on", "d")],
    }
    assert code_of(payload) == "not_connected"


def test_unused_vertex_not_connected():
    vs = BASE["vertices"] + [vertex("d", "dog")]
    assert code_of(variant(vertices=vs)) == "not_connected"


def test_duplicate_var():
    vs = [vertex("p", "person"), vertex("p", "car")]
    assert code_of(variant(vertices=vs)) == "duplicate_var"


def test_unknown_var():
    assert code_of(variant(edges=[edge("p", "in", "zzz")])) == "unknown_var"


def test_self_relation():
    assert code_of(variant(edges=[edge("p", "in", "p")])) == "self_relation"


def test_duplicate_edge():
    es = [edge("p", "in", "c"), edge("p", "in", "c")]
    assert code_of(variant(edges=es)) == "duplicate_edge"


def test_two_predicates_between_one_pair_allowed():
    es = [edge("p", "in", "c"), edge("p", "near", "c")]
    assert len(parse_query(variant(edges=es)).edges) == 2


def test_same_label_vertices_stay_distinct():
    vs = [vertex("car A", "car"), vertex("car B", "car"), vertex("r", "road")]
    es = [edge("car A", "on", "r"), edge("car B", "on", "r")]
    q = parse_query({"vertices": vs, "edges": es})
    assert [v.var for v in q.vertices] == ["car A", "car B", "r"]
    assert [v.label for v in q.vertices][:2] == ["car", "car"]


def test_three_distinct_vertices_example():
    vs = [vertex("person A", "person"), vertex("person B", "person"), vertex("car A", "car")]
    es = [edge("person A", "inside", "car A"), edge("person B", "beside", "car A")]
    q = parse_query({"vertices": vs, "edges": es})
    assert len(q.vertices) == 3 and len(q.edges) == 2


@pytest.mark.parametrize(
    "payload",
    [
        [],
        "query",
        None,
        {"vertices": BASE["vertices"]},
        {"edges": BASE["edges"]},
        variant(vertices="nope"),
        variant(vertices=["p"]),
        variant(vertices=[vertex("p", 5), vertex("c", "car")]),
        variant(vertices=[vertex("p", "   "), vertex("c", "car")]),
        variant(vertices=[vertex("p" * 51, "person"), vertex("c", "car")]),
        variant(edges=[edge("p", 7, "c")]),
        variant(edges=[{"src": "p", "dst": "c"}]),
    ],
)
def test_bad_request(payload):
    assert code_of(payload) == "bad_request"


def test_huge_lists_rejected_before_scanning():
    assert code_of(variant(vertices=[vertex(f"v{i}", "x") for i in range(10_000)])) == "too_many_vertices"
