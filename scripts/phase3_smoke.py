"""Phase 3 graph and Qt canvas smoke/performance check."""

from __future__ import annotations

import time

from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QApplication

from shsb.core.graph import Connection, Graph, GraphStore, Node
from shsb.desktop.canvas import CanvasScene


def build_reference_graph() -> Graph:
    graph = Graph()
    nodes = [
        Node.create(
            name=f"Node {index:02d}",
            x=(index % 6) * 240,
            y=(index // 6) * 150,
            data_type="int",
        )
        for index in range(30)
    ]
    for node in nodes:
        graph.add_node(node)

    edge_count = 0
    for target_index in range(1, len(nodes)):
        for source_index in range(target_index):
            if edge_count >= 50:
                break
            graph.add_connection(
                Connection.create(
                    (nodes[source_index].id, "out"),
                    (nodes[target_index].id, "in"),
                )
            )
            edge_count += 1
        if edge_count >= 50:
            break

    if len(graph.nodes) != 30 or len(graph.connections) != 50:
        raise RuntimeError("Reference graph does not meet the 30-node / 50-edge target")
    return graph


def main() -> int:
    app = QApplication.instance() or QApplication([])
    graph = build_reference_graph()
    restored = Graph.from_dict(graph.to_dict())

    if restored.to_dict() != graph.to_dict():
        raise AssertionError("Graph JSON round-trip changed the document")

    with __import__("tempfile").TemporaryDirectory(prefix="shsb-phase3-") as directory:
        target = f"{directory}/reference-graph.shsbg.json"
        GraphStore.save(graph, target)
        loaded = GraphStore.load(target)
        if loaded.to_dict() != graph.to_dict():
            raise AssertionError("GraphStore round-trip changed the document")

    start = time.perf_counter()
    scene = CanvasScene(loaded)
    app.processEvents()
    render_seconds = time.perf_counter() - start

    if len(scene.node_items) != 30:
        raise AssertionError(f"Expected 30 rendered nodes, got {len(scene.node_items)}")
    if len(scene.connection_items) != 50:
        raise AssertionError(
            f"Expected 50 rendered connections, got {len(scene.connection_items)}"
        )
    if scene.graph.validate():
        raise AssertionError(f"Loaded graph is invalid: {scene.graph.validate()}")

    print("Phase 3 smoke test: PASS")
    print(f"Graph model: {len(loaded.nodes)} nodes / {len(loaded.connections)} connections")
    print(f"Qt scene: {len(scene.node_items)} nodes / {len(scene.connection_items)} connections")
    print(f"Scene construction + event processing: {render_seconds:.4f}s")
    print("Graph validation: PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
