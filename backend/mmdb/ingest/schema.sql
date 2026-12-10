CREATE TABLE images(id INTEGER PRIMARY KEY, url TEXT, width INT, height INT, available INT, norm_sq INT NOT NULL DEFAULT 0);
CREATE TABLE objects(id INTEGER PRIMARY KEY, image_id INT, original_label TEXT, label TEXT, synset TEXT, x INT, y INT, w INT, h INT, merged_into INT);
CREATE TABLE object_merges(original_id INTEGER PRIMARY KEY, canonical_id INT, iou REAL, reason TEXT);
CREATE TABLE relations(image_id INT, subject_id INT, original_predicate TEXT, predicate TEXT, object_id INT, UNIQUE(subject_id, predicate, object_id));
CREATE TABLE label_index(label TEXT, image_id INT, n INT, PRIMARY KEY(label, image_id)) WITHOUT ROWID;
CREATE TABLE feature_index(subject TEXT, predicate TEXT, object TEXT, image_id INT, n INT, PRIMARY KEY(subject, predicate, object, image_id)) WITHOUT ROWID;
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE INDEX objects_image ON objects(image_id);
CREATE INDEX relations_image ON relations(image_id);
