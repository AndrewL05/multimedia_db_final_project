from mmdb.ingest.dedup import RawObject, iou, merge_duplicates


def obj(i, label="car", box=(0, 0, 100, 100), synset=None):
    return RawObject(i, label, label, synset, box)


def test_iou_values():
    assert iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0
    assert iou((0, 0, 10, 10), (20, 20, 10, 10)) == 0.0
    assert abs(iou((0, 0, 10, 10), (5, 0, 10, 10)) - 50 / 150) < 1e-9


def test_same_label_high_iou_merged_and_recorded():
    kept, merges, _ = merge_duplicates([obj(1), obj(2, box=(2, 2, 100, 100))], [])
    assert [o.id for o in kept] == [1]
    assert len(merges) == 1 and merges[0].original_id == 2 and merges[0].canonical_id == 1
    assert merges[0].iou > 0.8


def test_low_iou_cars_stay_separate():
    kept, merges, _ = merge_duplicates([obj(1), obj(2, box=(60, 0, 100, 100))], [])
    assert [o.id for o in kept] == [1, 2] and merges == []


def test_relation_between_boxes_blocks_merge():
    kept, merges, rels = merge_duplicates([obj(1), obj(2)], [(1, "next to", 2)])
    assert len(kept) == 2 and merges == [] and rels == [(1, "next to", 2)]


def test_conflicting_synsets_block_merge():
    a, b = obj(1, synset="car.n.01"), obj(2, synset="cable_car.n.01")
    assert len(merge_duplicates([a, b], [])[0]) == 2


def test_missing_synset_does_not_conflict():
    assert len(merge_duplicates([obj(1, synset="car.n.01"), obj(2)], [])[0]) == 1


def test_different_labels_stay_separate():
    assert len(merge_duplicates([obj(1), obj(2, label="truck")], [])[0]) == 2


def test_no_chaining_across_a_crowd():
    a = obj(1, box=(0, 0, 100, 100))
    b = obj(2, box=(10, 0, 100, 100))  # 90/110 = 0.818 with a
    c = obj(3, box=(20, 0, 100, 100))  # 0.818 with b, 80/120 = 0.667 with a
    kept, merges, _ = merge_duplicates([a, b, c], [])
    assert [o.id for o in kept] == [1, 3]
    assert [m.original_id for m in merges] == [2]


def test_relations_repointed_and_identical_collapsed():
    objs = [obj(1), obj(2, box=(1, 1, 100, 100)), obj(3, label="road", box=(500, 500, 10, 10))]
    _, _, rels = merge_duplicates(objs, [(1, "on", 3), (2, "on", 3), (2, "near", 3)])
    assert sorted(rels) == [(1, "near", 3), (1, "on", 3)]
