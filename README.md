# Photo relationship search

Search real photographs by how the things in them relate to each other, not just by what is in them. Ask for "a person in a car, and that same car on a road" and you get photos where that exact arrangement is labelled, then photos that come close, ranked three different ways so you can see how the choice of similarity measure changes the results.

Final project for Multimedia Database Systems. It leans on the graph retrieval chapter: scene graphs, inverted indexes, verification, graph edit distance, and measuring both speed and quality.

**Live demo:** http://44.214.123.106/. It runs on a single AWS EC2 t3.small instance (2 vCPU, 2 GB RAM, Ubuntu 24.04, us-east-1), with nginx in front of gunicorn and Flask, and the 477 MB SQLite database on its own disk.

## What it does

You build a query out of rows like `person | in | car` and `car | on | road`. Each object is a variable. If you pick "same car" in the second row, it's the same car as the first row; if you pick "another car", it's a different one. That difference is the whole point, and it's what a keyword search can't do.

For each query the app returns photos in two groups:

- **Exact:** the photo's labelled scene contains every object and every relationship in your query, with the right direction, and with distinct objects where you asked for distinct ones. A person *beside* a car is not a match for a person *in* a car.
- **Near:** the photo only partly matches. How they're ordered depends on which measure you choose.

Exact matches always come first. Every photo is marked Exact, Near, or Unverified (the last means the search ran out of time or steps before it could decide, and I'd rather say so than quietly call it a non-match). Open any photo and you see the matched objects boxed and labelled, with lines for each relationship that was found.

There is also a **Compare measures** tab that runs all three measures on the same query and puts their top ten side by side, along with how long each step took.

## Tech stack

| Layer | What I used |
|---|---|
| Data | [Visual Genome](https://homes.cs.washington.edu/~ranjay/visualgenome/): 108,077 photos with human-labelled objects, boxes and relationships |
| Database | SQLite (read-only at run time), with two inverted indexes built offline: label to photos, and (subject, predicate, object) to photos |
| Backend | Python 3.11+ (3.12 on the server), Flask, gunicorn |
| Frontend | React, TypeScript, Tailwind CSS |
| Hosting | AWS EC2 t3.small running Ubuntu 24.04, with nginx as the web server in front of gunicorn |

## The three similarity measures

| Measure | What it asks | Blind spot |
|---|---|---|
| **Edit cost** | How many changes would make this photo contain your query? A missing object costs 1. A missing, wrong or reversed relationship costs 1. Extra stuff in the photo is free. Lower is better. | Slowest to compute in the worst case, so it has limits (see below). |
| **Relation overlap** | How many of your relationships appear anywhere in the photo, even between different objects? Higher is better. | It doesn't check that the relationships involve the *same* objects, so two different cars can fool it. That is on purpose, to show the difference. |
| **Object counts** | Cosine similarity between the objects you named and every object in the photo. Higher is better. | Ignores relationships completely. Cluttered photos score lower. |

All three agree on the exact set, because exactness is checked by real subgraph matching and not by a score.

## How it works

1. **Data.** Visual Genome's human labels: objects with boxes, and subject-predicate-object relationships. One offline build turns them into a single SQLite file with two inverted indexes: object label to photos, and (subject, predicate, object) to photos, each with counts.
2. **Cleaning.** Labels are lowercased and de-articled, common plurals and predicate synonyms are folded together (`inside` = `in`, `wears` = `wearing`, `beside` = `by` = `next to`), and obviously duplicated boxes are merged. Compatibility is one-way: asking for `person` accepts `man`, `woman` and so on, but asking for `man` does not accept `person`. Nothing is thrown away silently: merges and exclusions are recorded.
3. **Candidates.** The indexes narrow 108,077 photos down to the ones worth looking at.
4. **Verification.** Exact matching is a backtracking search over mappings from your variables to distinct objects in the photo, checking each relationship as soon as both ends are mapped.
5. **Scoring and ranking.** The chosen measure orders the near matches. Ties break on a seeded hash of the photo id, so results are repeatable and don't favour low ids.
6. **Explanation.** The response includes which photo objects each query variable mapped to, which relationships were satisfied, and the measured time for retrieval, verification and scoring.

The matching and scoring code works on plain graph structures and doesn't import Flask or SQLite. That keeps it testable and would let it work on graphs from other sources later.

### Limits, stated honestly

Common labels like `person` produce very large candidate sets, so the search is bounded: at most 5,000 near candidates scored for edit cost, 100,000 matching steps per photo, and about 1.5 seconds of verification per query and measure. When any of these is hit, the response says which one and the page shows an "incomplete" notice, and counts read "at least N". On the ten test queries below none of them was hit.

## Results

### Is the index missing anything?

A full scan with no index and no limits was run on the real database for 10 fixed queries and all 3 measures (30 combinations). In all 30, the indexed exact set equals the full-scan exact set, and the top near scores are equal too.

### Speed

Measured on the deployed server, a t3.small (2 vCPU, 2 GB RAM), median of 3 warm runs per query. Time to receive the photos is not included, since photos load straight from Stanford into your browser.

| Measure | Median query | Slowest query |
|---|---|---|
| Relation overlap | 96 ms | 1.29 s |
| Edit cost | 345 ms | 1.38 s |
| Object counts | 1.05 s | 2.41 s |

28 of the 30 runs came in under my 2 second goal. The two that didn't are object counts on the biggest queries ("person wearing hat" at 2.14 s and "person next to person" at 2.41 s). The first query after the server has been idle is slower while the disk cache warms up (worst case 3.9 s). The Compare tab runs all three measures in one request, so it takes about the sum, roughly 5 seconds on the heaviest query. Raw numbers: `data/latency-ec2.json` (not committed) and `backend/mmdb/eval/benchmark.py`.

### Quality: Precision@10

For each of the 10 queries I looked at the actual photos and decided whether every relationship in the question is visible. The judging was blind: photos from all measures were pooled and shuffled, with no measure, rank or score shown. 245 photos in total.

Precision@10 is relevant photos in the top ten divided by ten, even if fewer than ten come back. I report it twice. **Served** is what the app actually shows (exact first). **Alone** ranks purely by the measure, with no exact-first grouping, which is what shows how the measures themselves differ.

| Measure | Served | Alone |
|---|---|---|
| Edit cost | 0.90 | 0.90 |
| Relation overlap | 0.87 | 0.86 |
| Object counts | 0.92 | 0.70 |

What I take from this:

- Ranked by object counts alone, quality falls to 0.70, and on three queries it drops to 0.2 or 0.3 (`person in car, that car on road`, `dog on bench`, `cat on table`). Knowing a photo has a dog and a bench doesn't mean the dog is on the bench.
- Edit cost and relation overlap are very close, because for most queries the top ten are all exact matches. They separate where exact matches run out: on "person sitting on bench and that bench next to tree" (only 3 exact matches in the whole dataset) edit cost gets 0.70 and overlap 0.40.
- Object counts looks best in the "served" column, but that is the exact-first grouping doing the work, not the measure. With ten queries and one judge, differences of a few hundredths should not be read as a winner.

Per query, Precision@10 as served / alone:

| Query | Objects | Overlap | Edit |
|---|---|---|---|
| q01 person riding horse | 1.00 / 0.90 | 0.90 / 0.90 | 0.90 / 0.90 |
| q02 person holding umbrella | 0.90 / 0.90 | 0.70 / 0.70 | 0.70 / 0.70 |
| q03 person in car, that car on road | 1.00 / 0.30 | 0.90 / 0.80 | 0.90 / 0.90 |
| q04 car on street | 0.90 / 0.90 | 1.00 / 1.00 | 1.00 / 1.00 |
| q05 dog on bench | 1.00 / 0.30 | 1.00 / 1.00 | 1.00 / 1.00 |
| q06 person wearing hat | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| q07 cat on table | 0.70 / 0.20 | 0.80 / 0.80 | 0.80 / 0.80 |
| q08 person next to person | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| q09 person riding horse, that horse on beach | 1.00 / 0.90 | 1.00 / 1.00 | 1.00 / 1.00 |
| q10 person sitting on bench, that bench next to tree | 0.70 / 0.60 | 0.40 / 0.40 | 0.70 / 0.70 |

## Run it yourself

You need Python 3.11+ and Node 20+. Building the database parses about 1.1 GB of JSON and needs several GB of memory; it took about two minutes on my laptop.

```bash
# 1. backend setup
cd backend
python -m venv .venv
.venv/Scripts/activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt

# 2. get Visual Genome and build the database (one time)
python -m mmdb.ingest.download --out ../data
python -m mmdb.ingest.build_db --input ../data --db ../data/mmdb.sqlite --iou 0.8

# 3. start the API on port 5000
set MMDB_DB=../data/mmdb.sqlite   # macOS/Linux: export MMDB_DB=../data/mmdb.sqlite
python -m mmdb.api
```

In a second terminal:

```bash
cd frontend
npm ci
npm run dev                       # http://localhost:5173, proxies /api to port 5000
```

Optional extras:

```bash
python -m mmdb.ingest.check_images --db ../data/mmdb.sqlite     # HEAD-check every photo URL (slow)
python -m mmdb.eval.benchmark --db ../data/mmdb.sqlite --verify # indexed vs full scan (slow)
python -m mmdb.eval.benchmark --db ../data/mmdb.sqlite --out latency.json
python -m mmdb.eval.judge make --db ../data/mmdb.sqlite --out ../data/eval   # then judge in the browser
python -m mmdb.eval.judge score --out ../data/eval              # prints both Precision@10 tables
```

Tests:

```bash
cd backend && python -m pytest -q        # 189 tests
cd frontend && npm test                  # 20 tests
```

## API

| Endpoint | What it does |
|---|---|
| `GET /api/vocab?kind=label\|predicate&q=` | Autocomplete suggestions |
| `POST /api/search` | One measure: ranked photos, mappings, boxes, timings. Body: `query`, `measure`, `offset`, `limit` |
| `POST /api/compare` | All three measures on one query |
| `GET /api/stats` | Dataset and build numbers |

A query looks like `{"vertices": [{"var": "p", "label": "person"}, {"var": "c", "label": "car"}], "edges": [{"src": "p", "predicate": "in", "dst": "c"}]}`. It must be connected, with at most 6 objects and 8 relationships. An unknown word returns a normal response with a warning and no results.

## Project layout

```
backend/mmdb/     graph types, normalisation, matching/, scoring/, index, ranking, api, ingest/, eval/
backend/tests/    189 tests
frontend/src/     React + TypeScript + Tailwind query builder, results, detail and compare views
```

## Credits

Photos and labels are from [Visual Genome](https://homes.cs.washington.edu/~ranjay/visualgenome/) (Krishna et al.), used under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 
