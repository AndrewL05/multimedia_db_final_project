"""Read-only access to the SQLite database: vocabulary, index lookups, scene graphs."""
from __future__ import annotations

import itertools
import sqlite3
import threading
from pathlib import Path
from typing import Iterable, Iterator, Literal

from .graph import QueryGraph, SceneGraph, SceneObject, SceneRelation
from .normalize import expand_label, expand_predicate
from .scoring.overlap import Feature

CHUNK = 900


def _chunks(ids: Iterable[int]) -> Iterator[list[int]]:
    it = iter(ids)
    while chunk := list(itertools.islice(it, CHUNK)):
        yield chunk


def _marks(n: int) -> str:
    return ",".join("?" * n)


class IndexStore:
    def __init__(self, db_path: str | Path):
        self._uri = f"file:{Path(db_path).as_posix()}?mode=ro"
        self._local = threading.local()
        self._all: list[sqlite3.Connection] = []
        self._lock = threading.Lock()

    @property
    def con(self) -> sqlite3.Connection:
        con = getattr(self._local, "con", None)
        if con is None:
            con = sqlite3.connect(self._uri, uri=True, check_same_thread=False)
            self._local.con = con
            with self._lock:
                self._all.append(con)
        return con

    def release(self) -> None:
        """Close the calling thread's connection. Call when a thread is done with the store."""
        con = getattr(self._local, "con", None)
        if con is None:
            return
        self._local.con = None
        with self._lock:
            if con in self._all:
                self._all.remove(con)
        con.close()

    def close(self) -> None:
        with self._lock:
            for con in self._all:
                con.close()
            self._all.clear()
        self._local = threading.local()

    # vocabulary
    def _vocab_sql(self, kind: str) -> str:
        if kind == "label":
            return "SELECT label, SUM(n) AS c FROM label_index WHERE label LIKE ? ESCAPE '!' GROUP BY label ORDER BY c DESC, label LIMIT ?"
        if kind == "predicate":
            return "SELECT predicate, SUM(n) AS c FROM feature_index WHERE predicate LIKE ? ESCAPE '!' GROUP BY predicate ORDER BY c DESC, predicate LIMIT ?"
        raise ValueError(kind)

    def vocab(self, kind: Literal["label", "predicate"], prefix: str, limit: int = 20) -> list[str]:
        safe = prefix.replace("!", "!!").replace("%", "!%").replace("_", "!_")
        return [r[0] for r in self.con.execute(self._vocab_sql(kind), (safe + "%", limit))]

    def known(self, kind: Literal["label", "predicate"], term: str) -> bool:
        if kind == "label":
            sql = "SELECT 1 FROM label_index WHERE label=? LIMIT 1"
        elif kind == "predicate":
            sql = "SELECT 1 FROM feature_index WHERE predicate=? LIMIT 1"
        else:
            raise ValueError(kind)
        return self.con.execute(sql, (term,)).fetchone() is not None

    # candidate lookups
    def _edge_features(self, q: QueryGraph) -> list[set[Feature]]:
        label = {v.var: v.label for v in q.vertices}
        return [
            {
                (s, p, o)
                for s in expand_label(label[e.src])
                for p in expand_predicate(e.predicate)
                for o in expand_label(label[e.dst])
            }
            for e in q.edges
        ]

    def exact_candidates(self, q: QueryGraph) -> set[int]:
        result: set[int] | None = None
        for feats in self._edge_features(q):
            images = {
                r[0]
                for f in feats
                for r in self.con.execute(
                    "SELECT image_id FROM feature_index WHERE subject=? AND predicate=? AND object=?", f
                )
            }
            result = images if result is None else result & images
            if not result:
                return set()
        return result or set()

    def label_rows(self, labels: set[str]) -> Iterator[tuple[int, str, int]]:
        ordered = sorted(labels)
        for i in range(0, len(ordered), CHUNK):
            part = ordered[i:i + CHUNK]
            yield from self.con.execute(
                f"SELECT image_id, label, n FROM label_index WHERE label IN ({_marks(len(part))})", part
            )

    def feature_rows(self, q: QueryGraph) -> Iterator[tuple[int, Feature, int]]:
        wanted: set[Feature] = set().union(*self._edge_features(q)) if q.edges else set()
        for f in sorted(wanted):
            for image_id, n in self.con.execute(
                "SELECT image_id, n FROM feature_index WHERE subject=? AND predicate=? AND object=?", f
            ):
                yield image_id, f, n

    # per-image data
    def norm_sq(self, ids: Iterable[int]) -> dict[int, int]:
        out: dict[int, int] = {}
        for chunk in _chunks(ids):
            out.update(self.con.execute(
                f"SELECT id, norm_sq FROM images WHERE id IN ({_marks(len(chunk))})", chunk))
        return out

    def load_graphs(self, ids: Iterable[int]) -> dict[int, SceneGraph]:
        objects: dict[int, list[SceneObject]] = {}
        relations: dict[int, list[SceneRelation]] = {}
        seen: list[int] = []
        for chunk in _chunks(ids):
            seen += chunk
            marks = _marks(len(chunk))
            for oid, iid, label, x, y, w, h in self.con.execute(
                f"SELECT id, image_id, label, x, y, w, h FROM objects "
                f"WHERE image_id IN ({marks}) AND merged_into IS NULL ORDER BY id", chunk):
                objects.setdefault(iid, []).append(SceneObject(oid, label, (x, y, w, h)))
            for iid, s, p, o in self.con.execute(
                f"SELECT image_id, subject_id, predicate, object_id FROM relations "
                f"WHERE image_id IN ({marks}) ORDER BY rowid", chunk):
                relations.setdefault(iid, []).append(SceneRelation(s, p, o))
        return {
            i: SceneGraph(i, tuple(objects.get(i, [])), tuple(relations.get(i, [])))
            for i in seen if i in objects
        }

    def image_meta(self, ids: Iterable[int]) -> dict[int, dict]:
        out: dict[int, dict] = {}
        for chunk in _chunks(ids):
            for iid, url, w, h, avail in self.con.execute(
                f"SELECT id, url, width, height, available FROM images WHERE id IN ({_marks(len(chunk))})", chunk):
                out[iid] = {"url": url, "width": w, "height": h, "available": avail}
        return out

    def all_image_ids(self) -> list[int]:
        return [r[0] for r in self.con.execute("SELECT id FROM images ORDER BY id")]

    def stats(self) -> dict:
        out: dict = {}
        for k, v in self.con.execute("SELECT key, value FROM meta"):
            try:
                out[k] = int(v)
            except ValueError:
                try:
                    out[k] = float(v)
                except ValueError:
                    out[k] = v
        return out
