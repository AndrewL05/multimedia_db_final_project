from mmdb.graph import (
    QueryEdge,
    QueryGraph,
    QueryVertex,
    SceneGraph,
    SceneObject,
    SceneRelation,
)


def Q(vertices: dict[str, str], edges: list[tuple[str, str, str]]) -> QueryGraph:
    return QueryGraph(
        tuple(QueryVertex(v, label) for v, label in vertices.items()),
        tuple(QueryEdge(s, p, d) for s, p, d in edges),
    )


def S(
    objects: dict[int, str],
    relations: list[tuple[int, str, int]],
    image_id: int = 1,
) -> SceneGraph:
    return SceneGraph(
        image_id,
        tuple(SceneObject(i, label, (0, 0, 10, 10)) for i, label in objects.items()),
        tuple(SceneRelation(s, p, d) for s, p, d in relations),
    )
