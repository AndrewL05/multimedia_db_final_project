"""Build the SQLite database (objects, relations, indexes) from Visual Genome JSON files."""
from __future__ import annotations

import argparse
import json
import sqlite3
import time
from collections import Counter
from pathlib import Path

from ..normalize import norm_label, norm_predicate
from .dedup import RawObject, merge_duplicates

SCHEMA = Path(__file__).with_name("schema.sql")


def _name(o: dict) -> str:
    return (o.get("name") or (o.get("names") or [""])[0] or "").strip()


def _raw(o: dict) -> RawObject | None:
    original = _name(o)
    label = norm_label(original)
    if not label:
        return None
    synsets = o.get("synsets") or []
    box = (int(o["x"]), int(o["y"]), int(o["w"]), int(o["h"]))
    return RawObject(int(o["object_id"]), label, original, synsets[0] if synsets else None, box)


def build(input_dir: Path, db_path: Path, threshold: float = 0.8) -> dict:
    started = time.time()
    input_dir, db_path = Path(input_dir), Path(db_path)
    images = json.loads((input_dir / "image_data.json").read_text(encoding="utf-8"))
    objects_by_image = {
        e["image_id"]: e["objects"]
        for e in json.loads((input_dir / "objects.json").read_text(encoding="utf-8"))
    }
    rels_by_image = {
        e["image_id"]: e["relationships"]
        for e in json.loads((input_dir / "relationships.json").read_text(encoding="utf-8"))
    }
    if db_path.exists():
        db_path.unlink()
    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA.read_text(encoding="utf-8"))
    stats: Counter[str] = Counter()

    for img in images:
        iid = img["image_id"]
        raw: dict[int, RawObject] = {}
        empty_ids: set[int] = set()
        sources = list(objects_by_image.get(iid, []))
        for r in rels_by_image.get(iid, []):
            sources += [r["subject"], r["object"]]
        for o in sources:
            oid = int(o["object_id"])
            if oid in raw or oid in empty_ids:
                continue
            obj = _raw(o)
            if obj is None:
                empty_ids.add(oid)
                stats["excluded_empty_label_objects"] += 1
            else:
                raw[oid] = obj

        triples: list[tuple[int, str, int]] = []
        original_pred: dict[tuple[int, str, int], str] = {}
        for r in rels_by_image.get(iid, []):
            s, o = int(r["subject"]["object_id"]), int(r["object"]["object_id"])
            if s not in raw or o not in raw:
                stats["excluded_empty_label_relations"] += 1
                continue
            pred = norm_predicate(r["predicate"] or "")
            if not pred:
                stats["excluded_empty_predicate"] += 1
                continue
            if s == o:
                stats["excluded_self_relation"] += 1
                continue
            triples.append((s, pred, o))
            original_pred.setdefault((s, pred, o), r["predicate"].strip())

        kept, merges, relations = merge_duplicates(list(raw.values()), triples, threshold)
        canon = {m.original_id: m.canonical_id for m in merges}
        merged_into = canon
        label_of = {o.id: o.label for o in kept}

        con.execute("INSERT INTO images(id,url,width,height) VALUES(?,?,?,?)",
                    (iid, img.get("url"), img.get("width"), img.get("height")))
        con.executemany(
            "INSERT INTO objects VALUES(?,?,?,?,?,?,?,?,?,?)",
            [(o.id, iid, o.original_label, o.label, o.synset, *o.box, merged_into.get(o.id))
             for o in raw.values()],
        )
        con.executemany(
            "INSERT INTO object_merges VALUES(?,?,?,?)",
            [(m.original_id, m.canonical_id, m.iou, m.reason) for m in merges],
        )
        rel_rows = []
        for s, p, o in relations:
            first = next(
                (original_pred[k] for k in original_pred
                 if canon.get(k[0], k[0]) == s and k[1] == p and canon.get(k[2], k[2]) == o),
                p,
            )
            rel_rows.append((iid, s, first, p, o))
        con.executemany("INSERT INTO relations VALUES(?,?,?,?,?)", rel_rows)

        labels = Counter(o.label for o in kept)
        con.executemany("INSERT INTO label_index VALUES(?,?,?)", [(l, iid, n) for l, n in labels.items()])
        feats = Counter((label_of[s], p, label_of[o]) for s, p, o in relations)
        con.executemany(
            "INSERT INTO feature_index VALUES(?,?,?,?,?)",
            [(s, p, o, iid, n) for (s, p, o), n in feats.items()],
        )
        con.execute("UPDATE images SET norm_sq=? WHERE id=?", (sum(n * n for n in labels.values()), iid))
        stats["images"] += 1
        stats["objects"] += len(raw)
        stats["merges"] += len(merges)
        stats["relations"] += len(relations)

    stats = dict(stats)
    for key in ("excluded_empty_label_objects", "excluded_empty_label_relations",
                "excluded_empty_predicate", "excluded_self_relation", "merges"):
        stats.setdefault(key, 0)
    con.commit()
    con.close()
    stats["build_seconds"] = round(time.time() - started, 2)
    stats["db_bytes"] = db_path.stat().st_size
    con = sqlite3.connect(db_path)
    meta = {**stats, "iou_threshold": threshold}
    con.executemany("INSERT INTO meta VALUES(?,?)", [(k, str(v)) for k, v in meta.items()])
    con.commit()
    con.close()
    return stats


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--db", required=True)
    ap.add_argument("--iou", type=float, default=0.8)
    args = ap.parse_args()
    print(json.dumps(build(Path(args.input), Path(args.db), args.iou), indent=2))
