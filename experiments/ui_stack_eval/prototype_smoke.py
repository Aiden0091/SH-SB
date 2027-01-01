"""Headless integration smoke for the isolated UI-stack prototype."""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

os.environ.setdefault("QT_PREFERRED_BINDING", "PySide6")
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QDockWidget

from prototype_app import PrototypeMainWindow


def main() -> None:
    app = QApplication.instance() or QApplication([])
    window = PrototypeMainWindow()
    window.show()
    app.processEvents()

    assert window.tabs.count() == 1
    assert window.tabs.tabText(0) == "Welcome"
    assert window.project_dock.features() & QDockWidget.DockWidgetFeature.DockWidgetMovable
    assert window.project_dock.features() & QDockWidget.DockWidgetFeature.DockWidgetFloatable

    with tempfile.TemporaryDirectory(prefix="shsb-ui-prototype-") as temp_dir:
        project = Path(temp_dir)
        sample = project / "main.py"
        sample.write_text("def hello(name: str) -> str:\n    return name\n", encoding="utf-8")

        window.project_root = project
        window.explorer.set_project(project)
        window.open_file(sample)
        editor = window._editors[str(sample.resolve())]
        assert editor.editor.toPlainText().startswith("def hello")
        editor.editor.setPlainText(
            "def hello(name: str) -> str:\n    return 'hello ' + name\n"
        )
        editor.save()
        assert "hello " in sample.read_text(encoding="utf-8")

        graph_widget = window.create_blueprint()
        app.processEvents()
        graph = window._graph
        assert graph is not None
        assert len(graph.all_nodes()) == 3
        assert len(graph.all_nodes()[0].outputs()) == 2
        assert len(graph.all_nodes()[0].inputs()) == 2

        graph_path = project / "prototype.graph.json"
        graph.save_session(str(graph_path))
        payload = json.loads(graph_path.read_text(encoding="utf-8"))
        assert payload
        graph.load_session(str(graph_path))
        app.processEvents()
        assert len(graph.all_nodes()) == 3
        assert window.tabs.currentWidget() is graph_widget

    window.close()
    app.processEvents()
    print(
        "UI prototype smoke: PASS "
        "(Welcome, docking, Code tab, NodeGraphQt nodes/ports, JSON round-trip)"
    )


if __name__ == "__main__":
    main()
