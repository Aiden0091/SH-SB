"""Isolated NodeGraphQt + PySide6 compatibility and feature probe."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_PREFERRED_BINDING", "PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from NodeGraphQt import VERSION, BaseNode, NodeGraph
from PySide6.QtWidgets import QApplication
from Qt import __binding__ as qt_binding


class SHSBExecutionNode(BaseNode):
    """Visual experiment: execution-flow ports and typed data ports."""

    __identifier__ = "io.shsb.experiment"
    NODE_NAME = "SH-SB Function"

    def __init__(self):
        super().__init__()
        self.add_input("Exec In", color=(225, 230, 240), multi_input=True)
        self.add_input("Value", color=(72, 185, 232), multi_input=True)
        self.add_output("Exec Out", color=(225, 230, 240), multi_output=True)
        self.add_output("Result", color=(85, 198, 164), multi_output=True)
        self.add_text_input(
            "literal_value",
            label="Value",
            text="42",
            placeholder_text="Python expression",
            tooltip="Prototype value editor; it does not execute code.",
        )


def run_probe() -> dict:
    if qt_binding != "PySide6":
        raise RuntimeError(f"NodeGraphQt selected {qt_binding!r}, expected PySide6")

    app = QApplication.instance() or QApplication([])
    graph = NodeGraph()
    graph.register_node(SHSBExecutionNode)
    graph.set_pipe_style(1)
    graph_widget = graph.widget
    graph_widget.resize(1000, 720)
    graph_widget.show()

    source = graph.create_node(
        "io.shsb.experiment.SHSBExecutionNode",
        name="Source Function",
        pos=(80, 140),
        color="#244d68",
    )
    transform = graph.create_node(
        "io.shsb.experiment.SHSBExecutionNode",
        name="Transform Function",
        pos=(420, 140),
        color="#354b72",
    )
    sink = graph.create_node(
        "io.shsb.experiment.SHSBExecutionNode",
        name="Output",
        pos=(760, 140),
        color="#225347",
    )

    source.output(0).connect_to(transform.input(0))
    source.output(1).connect_to(transform.input(1))
    transform.output(0).connect_to(sink.input(0))
    transform.output(1).connect_to(sink.input(1))

    if source.get_property("literal_value") != "42":
        raise AssertionError("Embedded node value widget did not persist its default value")
    if len(graph.all_nodes()) != 3:
        raise AssertionError("NodeGraphQt failed to create all three prototype nodes")

    app.processEvents()
    with tempfile.TemporaryDirectory(prefix="shsb-nodegraphqt-") as temp_dir:
        session_path = Path(temp_dir) / "prototype.graph.json"
        graph.save_session(str(session_path))
        serialized = json.loads(session_path.read_text(encoding="utf-8"))
        if not serialized:
            raise AssertionError("NodeGraphQt wrote an empty session")
        graph.load_session(str(session_path))
        app.processEvents()
        if len(graph.all_nodes()) != 3:
            raise AssertionError("NodeGraphQt session restore lost prototype nodes")

    result = {
        "status": "PASS",
        "qt_binding": qt_binding,
        "nodegraphqt_version": VERSION,
        "nodes_created": 3,
        "connections_created": 4,
        "execution_and_data_port_labels": True,
        "embedded_value_widget": True,
        "session_json_round_trip": True,
        "session_schema": "NodeGraphQt-native (not SH-SB GraphStore)",
    }
    graph_widget.close()
    app.processEvents()
    return result


if __name__ == "__main__":
    print(json.dumps(run_probe(), indent=2))
