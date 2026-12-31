import pytest

from shsb.core.graph import (
    CommandStack,
    Connection,
    Graph,
    GraphStore,
    GraphValidationError,
    Node,
    NodeGroup,
)


def test_graph_round_trip_30_nodes_50_connections():
    graph = Graph()
    nodes = [Node.create(f"Node {index}") for index in range(30)]
    for node in nodes:
        graph.add_node(node)

    connection_count = 0
    for target_index in range(1, len(nodes)):
        for source_index in range(target_index):
            if connection_count == 50:
                break
            graph.add_connection(
                Connection.create(
                    (nodes[source_index].id, "out"),
                    (nodes[target_index].id, "in"),
                )
            )
            connection_count += 1
        if connection_count == 50:
            break

    restored = Graph.from_dict(graph.to_dict())
    assert len(restored.nodes) == 30
    assert len(restored.connections) == 50
    assert restored.to_dict() == graph.to_dict()


def test_graph_rejects_incompatible_pin_types():
    graph = Graph()
    source = Node.create(data_type="number")
    target = Node.create(data_type="text")
    graph.add_node(source)
    graph.add_node(target)

    with pytest.raises(GraphValidationError, match="Incompatible pin types"):
        graph.add_connection(
            Connection.create((source.id, "out"), (target.id, "in"))
        )


def test_graph_rejects_self_connections_and_duplicate_edges():
    graph = Graph()
    source = Node.create("Source")
    target = Node.create("Target")
    graph.add_node(source)
    graph.add_node(target)

    with pytest.raises(GraphValidationError, match="Self-connections"):
        graph.add_connection(
            Connection.create((source.id, "out"), (source.id, "in"))
        )

    graph.add_connection(
        Connection.create((source.id, "out"), (target.id, "in"))
    )
    with pytest.raises(GraphValidationError, match="Duplicate connection"):
        graph.add_connection(
            Connection.create((source.id, "out"), (target.id, "in"))
        )


def test_group_membership_survives_serialization_and_removal():
    graph = Graph()
    first, second, third = (Node.create(name) for name in ("One", "Two", "Three"))
    for node in (first, second, third):
        graph.add_node(node)

    group = NodeGroup("group-1", "Pair", [first.id, second.id])
    graph.add_group(group)
    restored = Graph.from_dict(graph.to_dict())

    assert restored.nodes[first.id].group_id == group.id
    assert restored.nodes[second.id].group_id == group.id
    assert set(restored.groups[group.id].node_ids) == {first.id, second.id}

    restored.remove_node(first.id)
    assert group.id not in restored.groups
    assert restored.nodes[second.id].group_id is None
    assert restored.validate() == []


def test_graph_store_round_trip(tmp_path):
    graph = Graph()
    source, target = Node.create("Source"), Node.create("Target")
    graph.add_node(source)
    graph.add_node(target)
    graph.add_connection(
        Connection.create((source.id, "out"), (target.id, "in"))
    )

    path = tmp_path / "graph.json"
    GraphStore.save(graph, path)
    assert GraphStore.load(path).to_dict() == graph.to_dict()


def test_command_stack_does_not_record_failed_mutation():
    graph = Graph()
    node = Node.create()
    graph.add_node(node)
    history = CommandStack(graph)

    with pytest.raises(GraphValidationError, match="Duplicate node id"):
        history.execute(lambda current: current.add_node(node))

    assert not history.undo()
    assert list(graph.nodes) == [node.id]
