from __future__ import annotations

import argparse
import html
import json
import random
import statistics
from pathlib import Path
from typing import Mapping, Sequence

from ..budget import Budget
from ..candidates import Measure, retrieve
from ..graph import QueryGraph
from ..index import IndexStore
from ..matching.exact import find_exact
from ..normalize import COMPAT, normalize_query
from ..ranking import search, tie_key
from ..scoring.object_counts import cosine_from_stats
from ..scoring.overlap import relation_overlap
from ..validate import parse_query
from .benchmark import UNLIMITED, _queries

MEASURES: tuple[Measure, ...] = ("objects", "overlap", "edit")
TOP = 10


def ranked_by_measure(store: IndexStore, q: QueryGraph, measure: Measure, top: int = TOP) -> list[int]:
    """Top images by the measure alone: no exact-first grouping and no limits."""
    if measure == "edit":
        # Cost 0 is exactly an exact match, so ordering by cost already is the measure's own order.
        result = search(store, q, "edit", UNLIMITED, limit=top)
        return [h.image_id for h in result.results]
    cand = retrieve(store, q, measure)
    ids = set(cand.exact) | set(cand.labels if measure == "objects" else cand.features)
    norms = store.norm_sq(ids) if measure == "objects" else {}
    scored = []
    for image_id in ids:
        if measure == "objects":
            value = cosine_from_stats(q, cand.labels.get(image_id, {}), norms.get(image_id, 0), COMPAT)
        else:
            value = relation_overlap(q, cand.features.get(image_id, {}), COMPAT)
        if value > 0:
            scored.append((-value, tie_key(image_id), image_id))
    scored.sort()
    return [i for _, _, i in scored[:top]]


def pool(runs: Mapping[str, Sequence[int]], seed: int = 2026) -> list[int]:
    """Unique image ids from every run, shuffled the same way every time."""
    ids = sorted({i for ranked in runs.values() for i in ranked})
    random.Random(seed).shuffle(ids)
    return ids


def precision_at_10(ranked: Sequence[int], judged: Mapping[int, bool]) -> float:
    """Relevant photos in the first ten, divided by ten (also when fewer come back)."""
    return sum(1 for i in ranked[:TOP] if judged[i]) / TOP


def _annotation_exact(store: IndexStore, q: QueryGraph, ids: Sequence[int]) -> list[int]:
    graphs = store.load_graphs(ids)
    return sorted(
        i for i, g in graphs.items() if find_exact(q, g, COMPAT, Budget(10**9)).status == "exact"
    )


def score_tables(runs: Mapping[str, dict], judgments: Mapping[str, Mapping[int, bool]]) -> list[dict]:
    rows = []
    for qid, run in runs.items():
        exact = set(run["annotation_exact"])
        for measure in MEASURES:
            served, alone = run["served"][measure], run["alone"][measure]
            rows.append({
                "query": qid,
                "text": run["text"],
                "measure": measure,
                "served": precision_at_10(served, judgments[qid]),
                "alone": precision_at_10(alone, judgments[qid]),
                "exact_in_served": sum(1 for i in served[:TOP] if i in exact),
                "exact_in_alone": sum(1 for i in alone[:TOP] if i in exact),
            })
    return rows


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Judge photos</title>
<style>
body{font:16px/1.5 system-ui,sans-serif;margin:0;color:#11242c;background:#f1f7f8}
header{position:sticky;top:0;background:#0f3a4a;color:#fff;padding:12px 20px;display:flex;gap:16px;align-items:center;z-index:2}
header strong{flex:1}button{font:inherit;cursor:pointer}
main{max-width:1200px;margin:0 auto;padding:20px}
section{margin-bottom:40px}h2{font-size:1.25rem;margin:0 0 4px}p.q{margin:0 0 12px;color:#3c5560}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:14px}
.card{background:#fff;border:1px solid #b4d0d7;border-radius:10px;overflow:hidden}
.card img{display:block;width:100%;aspect-ratio:4/3;object-fit:cover;background:#dcecef}
.card .b{display:grid;grid-template-columns:1fr 1fr;gap:6px;padding:8px}
.card .b button{min-height:40px;border:1px solid #b4d0d7;background:#fff;border-radius:6px}
.card .b button.on.yes{background:#a3206f;color:#fff;border-color:#a3206f}
.card .b button.on.no{background:#11242c;color:#fff;border-color:#11242c}
.dl{background:#a3206f;color:#fff;border:0;border-radius:6px;padding:8px 14px;font-weight:600}
</style></head><body>
<header><strong>Judge photos</strong><span id="count"></span><button class="dl" id="dl">Download judgments.json</button></header>
<main><p>For each photo, press <em>Relevant</em> only if every relationship in the question is visible in the photo itself.
Otherwise press <em>Not relevant</em>. Open the photo larger by clicking it. Your answers are saved in this browser.</p>
<div id="root"></div></main>
<script>
const DATA = __DATA__;
const KEY = "judgments-v1";
const saved = JSON.parse(localStorage.getItem(KEY) || "{}");
const root = document.getElementById("root");
let total = 0;
for (const q of DATA) {
  const sec = document.createElement("section");
  sec.innerHTML = `<h2>${q.text}</h2><p class="q">Is every relationship in this question visible in the photo?</p>`;
  const grid = document.createElement("div"); grid.className = "grid";
  for (const p of q.photos) {
    total++;
    const card = document.createElement("div"); card.className = "card";
    card.innerHTML = `<a href="${p.url}" target="_blank" rel="noreferrer"><img loading="lazy" src="${p.url}" alt="Photo ${p.id}"></a>
      <div class="b"><button class="yes">Relevant</button><button class="no">Not relevant</button></div>`;
    const [yes, no] = card.querySelectorAll("button");
    const paint = () => {
      const v = (saved[q.id] || {})[p.id];
      yes.className = "yes" + (v === true ? " on" : ""); no.className = "no" + (v === false ? " on" : "");
    };
    const set = (v) => { (saved[q.id] = saved[q.id] || {})[p.id] = v; localStorage.setItem(KEY, JSON.stringify(saved)); paint(); tally(); };
    yes.onclick = () => set(true); no.onclick = () => set(false); paint();
    grid.appendChild(card);
  }
  sec.appendChild(grid); root.appendChild(sec);
}
function tally() {
  let n = 0; for (const q of DATA) for (const p of q.photos) if ((saved[q.id] || {})[p.id] !== undefined) n++;
  document.getElementById("count").textContent = n + " of " + total + " judged";
}
tally();
document.getElementById("dl").onclick = () => {
  const blob = new Blob([JSON.stringify(saved, null, 1)], {type: "application/json"});
  const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "judgments.json"; a.click();
};
</script></body></html>
"""


def make(store: IndexStore, out_dir: Path) -> None:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    runs: dict[str, dict] = {}
    sections = []
    for item in _queries():
        q = normalize_query(parse_query(item["query"]))
        served = {m: [h.image_id for h in search(store, q, m, limit=TOP).results] for m in MEASURES}
        alone = {m: ranked_by_measure(store, q, m) for m in MEASURES}
        everything = pool({**{f"s{m}": v for m, v in served.items()}, **{f"a{m}": v for m, v in alone.items()}})
        runs[item["id"]] = {
            "text": item["text"],
            "served": served,
            "alone": alone,
            "annotation_exact": _annotation_exact(store, q, everything),
        }
        meta = store.image_meta(everything)
        sections.append({
            "id": item["id"],
            "text": html.escape(item["text"]),
            "photos": [{"id": i, "url": meta[i]["url"]} for i in everything if i in meta],
        })
    (out_dir / "runs.json").write_text(json.dumps(runs, indent=1), encoding="utf-8")
    (out_dir / "judge.html").write_text(PAGE.replace("__DATA__", json.dumps(sections)), encoding="utf-8")


def _print(rows: list[dict]) -> None:
    print(f"{'query':6} {'measure':8} {'P@10 served':>12} {'P@10 alone':>11} {'exact(served)':>14} {'exact(alone)':>13}")
    for r in rows:
        print(f"{r['query']:6} {r['measure']:8} {r['served']:12.2f} {r['alone']:11.2f} "
              f"{r['exact_in_served']:14d} {r['exact_in_alone']:13d}")
    print()
    for m in MEASURES:
        mine = [r for r in rows if r["measure"] == m]
        print(f"mean {m:8} served {statistics.mean(r['served'] for r in mine):.3f}  "
              f"alone {statistics.mean(r['alone'] for r in mine):.3f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=["make", "score"])
    ap.add_argument("--db", help="database, for make")
    ap.add_argument("--out", required=True, help="folder for runs.json, judge.html and judgments.json")
    args = ap.parse_args()
    out = Path(args.out)
    if args.command == "make":
        make(IndexStore(args.db), out)
        print("wrote", out / "judge.html")
    else:
        runs = json.loads((out / "runs.json").read_text(encoding="utf-8"))
        raw = json.loads((out / "judgments.json").read_text(encoding="utf-8"))
        judged = {q: {int(i): bool(v) for i, v in d.items()} for q, d in raw.items()}
        _print(score_tables(runs, judged))
