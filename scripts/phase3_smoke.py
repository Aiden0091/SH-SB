"""Phase 3 graph and Qt canvas smoke/performance check."""

from __future__ import annotations

import os
import tempfile
import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from shsb.core.graph import Connection, Graph, GraphStore, Node
from shsb.desktop.canvas import CanvasScene, CanvasView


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
        raise AssertionError("Graph serializer changed the document")

    with tempfile.TemporaryDirectory(prefix="shsb-phase3-") as directory:
        target = f"{directory}/reference-graph.shsbg.json"
        GraphStore.save(graph, target)
        loaded = GraphStore.load(target)
        if loaded.to_dict() != graph.to_dict():
            raise AssertionError("GraphStore changed the document")

    start = time.perf_counter()
    scene = CanvasScene(loaded)
    view = CanvasView(scene)
    view.resize(1440, 900)
    view.fitInView(
        scene.itemsBoundingRect().adjusted(-40, -40, 40, 40),
        Qt.AspectRatioMode.KeepAspectRatio,
    )
    view.show()
    app.processEvents()
    view.viewport().grab()
    render_seconds = time.perf_counter() - start

    if len(scene.node_items) != 30 or len(scene.connection_items) != 50:
        raise AssertionError("Qt scene did not render all 30 nodes and 50 connections")
    validation_errors = scene.graph.validate()
    if validation_errors:
        raise AssertionError(f"Graph validation failed: {validation_errors}")

    threshold = float(os.getenv("SHSB_PHASE3_MAX_SCENE_SECONDS", "5.0"))
    if render_seconds > threshold:
        raise AssertionError(
            f"Canvas scene took {render_seconds:.3f}s; limit is {threshold:.3f}s"
        )

    print("Phase 3 smoke test: PASS")
    print(f"Graph model: {len(loaded.nodes)} nodes / {len(loaded.connections)} connections")
    print(f"Qt scene: {len(scene.node_items)} nodes / {len(scene.connection_items)} connections")
    print(f"Scene construction, show and paint: {render_seconds:.4f}s (limit {threshold:.2f}s)")
    print("Graph validation: PASS")
    view.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
