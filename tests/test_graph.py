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
        graph.add_connection(Connection.create((source.id, "out"), (target.id, "in")))


def test_data_connections_require_exact_types_and_any_is_not_a_wildcard():
    graph = Graph()
    generic = Node.create("Generic", data_type="any")
    integer = Node.create("Integer", data_type="int")
    another_integer = Node.create("Another integer", data_type="int")
    floating = Node.create("Floating", data_type="float")
    for node in (generic, integer, another_integer, floating):
        graph.add_node(node)

    graph.add_connection(
        Connection.create((integer.id, "out"), (another_integer.id, "in"))
    )
    with pytest.raises(GraphValidationError, match="Incompatible pin types"):
        graph.add_connection(Connection.create((generic.id, "out"), (integer.id, "in")))
    with pytest.raises(GraphValidationError, match="Incompatible pin types"):
        graph.add_connection(Connection.create((integer.id, "out"), (floating.id, "in")))
    assert graph.validate() == []


def test_graph_rejects_self_connections_and_duplicate_edges():
    graph = Graph()
    source = Node.create("Source")
    target = Node.create("Target")
    graph.add_node(source)
    graph.add_node(target)

    with pytest.raises(GraphValidationError, match="Self-connections"):
        graph.add_connection(Connection.create((source.id, "out"), (source.id, "in")))

    graph.add_connection(Connection.create((source.id, "out"), (target.id, "in")))
    with pytest.raises(GraphValidationError, match="Duplicate connection"):
        graph.add_connection(Connection.create((source.id, "out"), (target.id, "in")))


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
    graph.add_connection(Connection.create((source.id, "out"), (target.id, "in")))

    path = tmp_path / "graph.json"
    GraphStore.save(graph, path)
    assert GraphStore.load(path).to_dict() == graph.to_dict()


def test_command_stack_rolls_back_partially_failed_mutation():
    graph = Graph()
    first = Node.create("First")
    second = Node.create("Second")
    graph.add_node(first)
    history = CommandStack(graph)

    def fail_after_partial_mutation(current):
        current.add_node(second)
        raise RuntimeError("simulated mutation failure")

    with pytest.raises(RuntimeError, match="simulated mutation failure"):
        history.execute(fail_after_partial_mutation)

    assert set(graph.nodes) == {first.id}
    assert not history.undo()


def test_graph_rejects_duplicate_pin_ids_and_orphan_group_references():
    graph = Graph()
    invalid_node = Node.create("Invalid")
    invalid_node.outputs[0].id = invalid_node.inputs[0].id
    with pytest.raises(GraphValidationError, match="duplicate pin ids"):
        graph.add_node(invalid_node)

    valid_node = Node.create("Orphan")
    payload = Graph()
    payload.add_node(valid_node)
    data = payload.to_dict()
    data["nodes"][0]["group_id"] = "missing-group"
    with pytest.raises(GraphValidationError, match="group reference"):
        Graph.from_dict(data)


def test_node_metadata_survives_graph_store_round_trip(tmp_path):
    graph = Graph()
    node = Node.create("External function", data_type="callable")
    node.metadata = {
        "kind": "function_reference",
        "import_path": "services.math_ops",
        "symbol": "multiply",
        "parameters": ["left", "right"],
        "defaults": {"right": "2"},
    }
    graph.add_node(node)

    path = tmp_path / "metadata.graph.json"
    GraphStore.save(graph, path)
    restored = GraphStore.load(path)

    assert restored.nodes[node.id].metadata == node.metadata
    assert restored.to_dict() == graph.to_dict()


def test_graph_rejects_non_object_node_metadata():
    graph = Graph()
    node = Node.create("Metadata")
    payload = graph.to_dict()
    payload["nodes"] = [
        {
            "id": node.id,
            "name": node.name,
            "x": node.x,
            "y": node.y,
            "group_id": None,
            "inputs": [{"id": "in", "name": "Input", "direction": "input"}],
            "outputs": [{"id": "out", "name": "Output", "direction": "output"}],
            "metadata": ["not", "an", "object"],
        }
    ]

    with pytest.raises(GraphValidationError, match="metadata must be an object"):
        Graph.from_dict(payload)


def test_graph_supports_multiple_sources_connected_to_one_input_pin():
    graph = Graph()
    source_a = Node.create("Source A")
    source_b = Node.create("Source B")
    target = Node.create("Target")
    for node in (source_a, source_b, target):
        graph.add_node(node)

    graph.add_connection(Connection.create((source_a.id, "out"), (target.id, "in")))
    graph.add_connection(Connection.create((source_b.id, "out"), (target.id, "in")))

    assert len(graph.connections) == 2
    assert graph.validate() == []


def test_graph_rejects_non_json_metadata_and_non_finite_positions():
    graph = Graph()
    node = Node.create("Invalid")
    node.metadata = {"bad": object()}
    with pytest.raises(GraphValidationError, match="metadata is not JSON serializable"):
        graph.add_node(node)

    invalid_position = Node.create("NaN")
    invalid_position.x = float("nan")
    with pytest.raises(GraphValidationError, match="finite numbers"):
        graph.add_node(invalid_position)
