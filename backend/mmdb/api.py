"""Flask API: vocabulary, single-measure search, three-measure comparison, dataset stats."""
from __future__ import annotations

import os
from dataclasses import asdict

from flask import Flask, abort, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

from .graph import QueryGraph
from .index import IndexStore
from .normalize import expand_label, expand_predicate, normalize_query
from .ranking import Limits, search
from .validate import QueryError, parse_query

MEASURES = ("objects", "overlap", "edit")
DEFAULT_LIMIT = 24
COMPARE_LIMIT = 10
MAX_LIMIT = 50
MAX_OFFSET = 1000
VOCAB_SIZE = 20
MAX_VOCAB_TEXT = 50


def _int_field(body: dict, key: str, default: int, low: int, high: int) -> int:
    value = body.get(key, default)
    if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
        raise QueryError("bad_request", f"{key} must be a whole number from {low} to {high}")
    return value


def _body() -> dict:
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        raise QueryError("bad_request", "send a JSON object")
    return body


def _prepare(body: dict) -> QueryGraph:
    """Validate, normalise, then validate again: two rows can become identical (inside, in)."""
    if "query" not in body:
        raise QueryError("bad_request", "missing query")
    normalised = normalize_query(parse_query(body["query"]))
    return parse_query({
        "vertices": [{"var": v.var, "label": v.label} for v in normalised.vertices],
        "edges": [{"src": e.src, "predicate": e.predicate, "dst": e.dst} for e in normalised.edges],
    })


def _warnings(store: IndexStore, q: QueryGraph) -> list[str]:
    out: list[str] = []
    for v in q.vertices:
        if not any(store.known("label", t) for t in expand_label(v.label)):
            out.append(f"no photo has an object called '{v.label}'")
    for p in dict.fromkeys(e.predicate for e in q.edges):
        if not any(store.known("predicate", t) for t in expand_predicate(p)):
            out.append(f"no photo has a relationship called '{p}'")
    return list(dict.fromkeys(out))


def _run(store: IndexStore, q: QueryGraph, measure: str, limits: Limits, offset: int, limit: int) -> dict:
    warnings = _warnings(store, q)
    if warnings:
        return {"results": [], "metrics": None, "incomplete": [], "unexamined": 0, "warnings": warnings}
    result = search(store, q, measure, limits, offset, limit)
    ids = [h.image_id for h in result.results]
    meta = store.image_meta(ids)
    graphs = store.load_graphs(ids)
    rows = []
    for h in result.results:
        graph = graphs.get(h.image_id)
        objects = {o.id: o for o in graph.objects} if graph else {}
        matches = [
            {"var": var, "label": objects[oid].label, "box": list(objects[oid].box)}
            for var, oid in h.mapping.items() if oid in objects
        ]
        rows.append({
            "image_id": h.image_id,
            **meta.get(h.image_id, {"url": None, "width": None, "height": None, "available": 0}),
            "status": h.status,
            "score": h.score,
            "bound": h.bound,
            "matches": matches,
            "satisfied": list(h.satisfied),
        })
    return {
        "results": rows,
        "metrics": asdict(result.metrics),
        "incomplete": result.incomplete,
        "unexamined": result.unexamined,
        "warnings": [],
    }


def _error(code: str, message: str, status: int):
    return jsonify({"error": {"code": code, "message": message}}), status


def create_app(db_path: str, static_dir: str | None = None, limits: Limits = Limits()) -> Flask:
    app = Flask(__name__, static_folder=None)
    store = IndexStore(db_path)

    @app.teardown_request
    def release_connection(_exc):
        # The dev server starts a new thread per request; close its connection or they pile up.
        store.release()

    @app.errorhandler(QueryError)
    def query_error(e: QueryError):
        return _error(e.code, e.message, 400)

    @app.errorhandler(HTTPException)
    def http_error(e: HTTPException):
        if request.path.startswith("/api/") or static_dir is None:
            code = {404: "not_found", 405: "method_not_allowed"}.get(e.code or 500, "bad_request")
            return _error(code, e.description or e.name, e.code or 500)
        return e

    @app.get("/api/vocab")
    def vocab():
        kind = request.args.get("kind")
        if kind not in ("label", "predicate"):
            raise QueryError("bad_request", "kind must be label or predicate")
        text = request.args.get("q", "").strip().lower()[:MAX_VOCAB_TEXT]
        return jsonify({"terms": store.vocab(kind, text, VOCAB_SIZE)})

    @app.post("/api/search")
    def search_route():
        body = _body()
        measure = body.get("measure", "edit")
        if not isinstance(measure, str) or measure not in MEASURES:
            raise QueryError("bad_request", f"measure must be one of {', '.join(MEASURES)}")
        offset = _int_field(body, "offset", 0, 0, MAX_OFFSET)
        limit = _int_field(body, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT)
        q = _prepare(body)
        return jsonify(_run(store, q, measure, limits, offset, limit))

    @app.post("/api/compare")
    def compare_route():
        body = _body()
        limit = _int_field(body, "limit", COMPARE_LIMIT, 1, MAX_LIMIT)
        q = _prepare(body)
        return jsonify({m: _run(store, q, m, limits, 0, limit) for m in MEASURES})

    @app.get("/api/stats")
    def stats():
        return jsonify(store.stats())

    if static_dir is not None:
        @app.get("/", defaults={"path": ""})
        @app.get("/<path:path>")
        def static_files(path: str):
            if path.startswith("api/"):
                abort(404)
            if path and os.path.isfile(os.path.join(static_dir, path)):
                return send_from_directory(static_dir, path)
            return send_from_directory(static_dir, "index.html")

    return app


if __name__ == "__main__":
    create_app(os.environ["MMDB_DB"]).run(port=5000)
