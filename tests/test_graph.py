from shsb.core.graph import Connection, Graph, GraphStore, GraphValidationError, Node


def test_graph_round_trip_30_nodes_50_connections():
    graph = Graph()
    nodes = [Node.create(f"Node {index}") for index in range(30)]
    for node in nodes:
        graph.add_node(node)
    count = 0
    for target in range(1, 30):
        for source in range(target):
            if count >= 50:
                break
            graph.add_connection(Connection.create((nodes[source].id, "out"),
                                                   (nodes[target].id, "in")))
            count += 1
        if count >= 50:
            break
    restored = Graph.from_dict(graph.to_dict())
    assert len(restored.nodes) == 30
    assert len(restored.connections) == 50
    assert restored.to_dict() == graph.to_dict()


def test_graph_rejects_bad_pin_types():
    graph = Graph()
    source = Node.create(data_type="number")
    target = Node.create(data_type="text")
    graph.add_node(source)
    graph.add_node(target)
    try:
        graph.add_connection(Connection.create((source.id, "out"), (target.id, "in")))
    except GraphValidationError:
        pass
    else:
        raise AssertionError("Invalid pin type connection was accepted")


def test_graph_store_round_trip(tmp_path):
    graph = Graph()
    graph.add_node(Node.create("Saved"))
    path = tmp_path / "graph.json"
    GraphStore.save(graph, path)
    assert GraphStore.load(path).to_dict() == graph.to_dict()
