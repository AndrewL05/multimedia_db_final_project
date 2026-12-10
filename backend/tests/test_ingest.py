import sqlite3
from pathlib import Path

import pytest

from mmdb.ingest.build_db import build

FIXTURE = Path(__file__).parent / "fixtures" / "vg"


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    db = tmp_path_factory.mktemp("db") / "t.sqlite"
    stats = build(FIXTURE, db, 0.8)
    con = sqlite3.connect(db)
    yield stats, con
    con.close()


def rows(con, sql):
    return con.execute(sql).fetchall()


def test_stats(built):
    stats, _ = built
    assert stats["images"] == 3
    assert stats["objects"] == 8
    assert stats["merges"] == 1
    assert stats["relations"] == 3
    assert stats["excluded_empty_label_objects"] == 1
    assert stats["excluded_empty_label_relations"] == 1
    assert stats["excluded_empty_predicate"] == 1
    assert stats["excluded_self_relation"] == 1
    assert stats["db_bytes"] > 0 and stats["build_seconds"] >= 0


def test_images_and_union_of_object_sources(built):
    _, con = built
    assert rows(con, "select id,url,width,height,available from images order by id") == [
        (1, "https://example.test/1.jpg", 800, 600, None),
        (2, "https://example.test/2.jpg", 640, 480, None),
        (3, "https://example.test/3.jpg", 500, 375, None),
    ]
    assert rows(con, "select label from objects where id=21") == [("bench",)]


def test_image_without_relations_is_present(built):
    _, con = built
    assert rows(con, "select count(*) from relations where image_id=2") == [(0,)]
    assert rows(con, "select norm_sq from images where id=2") == [(2,)]


def test_original_labels_kept_and_labels_normalised(built):
    _, con = built
    assert rows(con, "select original_label,label from objects where id in (2,10,21) order by id") == [
        ("A Car", "car"),
        ("men", "man"),
        ("Benches", "bench"),
    ]
    assert rows(con, "select original_predicate,predicate from relations where subject_id=1") == [
        ("Inside", "in")
    ]


def test_merge_recorded_and_original_kept(built):
    _, con = built
    assert rows(con, "select merged_into from objects where id=3") == [(2,)]
    assert rows(con, "select merged_into from objects where id=2") == [(None,)]
    (m,) = rows(con, "select original_id,canonical_id from object_merges")
    assert m == (3, 2)


def test_relations_repointed_and_collapsed(built):
    _, con = built
    assert rows(con, "select subject_id,predicate,object_id from relations where image_id=1 order by predicate") == [
        (1, "in", 2),
        (2, "on", 5),
    ]


def test_label_index_and_norm_sq(built):
    _, con = built
    assert rows(con, "select label,n from label_index where image_id=1 order by label") == [
        ("car", 1), ("man", 1), ("road", 1)
    ]
    assert rows(con, "select id,norm_sq from images order by id") == [(1, 3), (2, 2), (3, 2)]


def test_feature_index(built):
    _, con = built
    assert rows(con, "select subject,predicate,object,image_id,n from feature_index order by image_id, subject") == [
        ("car", "on", "road", 1, 1),
        ("man", "in", "car", 1, 1),
        ("dog", "on", "bench", 3, 1),
    ]


def test_stats_stored_in_meta(built):
    _, con = built
    assert rows(con, "select value from meta where key='images'") == [("3",)]
    assert rows(con, "select value from meta where key='iou_threshold'") == [("0.8",)]
