"""HEAD every image URL and record availability. Resumable: only rows with NULL are checked."""
from __future__ import annotations

import argparse
import sqlite3
import urllib.request
from concurrent.futures import ThreadPoolExecutor


def is_available(url: str, timeout: float = 10.0) -> int:
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "mmdb-image-check"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return int(200 <= resp.status < 300)
    except Exception:
        return 0


def check(db_path: str, limit: int | None = None, workers: int = 8) -> dict:
    con = sqlite3.connect(db_path)
    sql = "SELECT id, url FROM images WHERE available IS NULL ORDER BY id"
    if limit:
        sql += f" LIMIT {int(limit)}"
    todo = con.execute(sql).fetchall()
    done = 0
    with ThreadPoolExecutor(workers) as pool:
        for batch_start in range(0, len(todo), 200):
            batch = todo[batch_start:batch_start + 200]
            results = list(pool.map(lambda r: is_available(r[1]), batch))
            con.executemany("UPDATE images SET available=? WHERE id=?",
                            [(ok, r[0]) for ok, r in zip(results, batch)])
            con.commit()
            done += len(batch)
            print(f"checked {done}/{len(todo)}", flush=True)
    total, ok = con.execute("SELECT count(available), sum(available) FROM images").fetchone()
    con.close()
    return {"checked": total, "available": ok or 0, "failed": total - (ok or 0)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", required=True)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    print(check(a.db, a.limit, a.workers))
