import json

import pytest

from mmdb.index import IndexStore
from mmdb.ingest.build_db import build


def _obj(i, name, x):
    return {"object_id": i, "x": x, "y": 0, "w": 50, "h": 50, "names": [name], "synsets": []}


def _scene(image_id, objects, relations):
    """objects: {id: name}; relations: [(src, predicate, dst)]. Boxes are disjoint."""
    objs = [_obj(i, n, 100 * k) for k, (i, n) in enumerate(objects.items())]
    by_id = {o["object_id"]: o for o in objs}
    rels = [{"predicate": p, "subject": by_id[s], "object": by_id[d]} for s, p, d in relations]
    return (
        {"image_id": image_id, "url": f"https://example.test/{image_id}.jpg", "width": 500, "height": 400},
        {"image_id": image_id, "objects": objs},
        {"image_id": image_id, "relationships": rels},
    )


SCENES = [
    # 1: slide 6 scene 1
    _scene(1, {11: "person", 12: "car", 13: "road"}, [(11, "in", 12), (12, "on", 13)]),
    # 2: slide 6 scene 2 (beside, not in)
    _scene(2, {21: "person", 22: "car", 23: "road"}, [(21, "next to", 22), (22, "on", 23)]),
    # 3: slide 6 scene 3 (extra tree)
    _scene(3, {31: "person", 32: "car", 33: "road", 34: "tree"}, [(31, "in", 32), (32, "on", 33)]),
    # 4: slide 9 (person in one car, a different car on the road)
    _scene(4, {41: "person", 42: "car", 43: "car", 44: "road"}, [(41, "in", 42), (43, "on", 44)]),
    # 5: man sitting in car
    _scene(5, {51: "man", 52: "car", 53: "road"}, [(51, "sitting in", 52), (52, "on", 53)]),
]


@pytest.fixture(scope="session")
def db_path(tmp_path_factory):
    root = tmp_path_factory.mktemp("store")
    for name, k in (("image_data", 0), ("objects", 1), ("relationships", 2)):
        (root / f"{name}.json").write_text(json.dumps([s[k] for s in SCENES]), encoding="utf-8")
    db = root / "t.sqlite"
    build(root, db, 0.8)
    return db


@pytest.fixture(scope="session")
def store(db_path):
    s = IndexStore(db_path)
    yield s
    s.close()
