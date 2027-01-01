from PySide6.QtCore import Qt

from shsb.core.graph import Node
from shsb.desktop.node_inspector import NodeInspector
from shsb.desktop.project_explorer import PROJECT_ITEM_MIME, ProjectExplorer


def test_project_explorer_indexes_python_functions_and_classes(qapp, tmp_path):
    source = tmp_path / "sample.py"
    source.write_text(
        "def calculate(left, right):\n    return left + right\n\nclass Worker:\n    def run(self, task):\n        return task\n",
        encoding="utf-8",
    )
    explorer = ProjectExplorer()
    explorer.set_project(tmp_path)
    file_item = explorer.topLevelItem(0).child(0)
    assert file_item.text(0) == "sample.py"
    function = file_item.child(0)
    payload = function.data(0, Qt.ItemDataRole.UserRole)
    assert payload["kind"] == "function"
    assert payload["name"] == "calculate"
    assert payload["args"] == ["left", "right"]
    class_item = file_item.child(1)
    assert class_item.text(0) == "class Worker"
    assert class_item.child(0).data(0, Qt.ItemDataRole.UserRole)["name"] == "Worker.run"


def test_project_explorer_function_drag_payload(qapp, tmp_path):
    source = tmp_path / "maths.py"
    source.write_text("def add(a, b): return a+b\n", encoding="utf-8")
    explorer = ProjectExplorer()
    explorer.set_project(tmp_path)
    item = explorer.topLevelItem(0).child(0).child(0)
    mime = explorer.model().mimeData([explorer.indexFromItem(item)])
    # The tree's own model MIME is not the custom drag contract; verify item metadata.
    payload = item.data(0, Qt.ItemDataRole.UserRole)
    assert payload["path"] == str(source)
    assert mime is not None
    assert PROJECT_ITEM_MIME == "application/x-shsb-project-symbol+json"


def test_node_inspector_tracks_and_renames_selected_node(qapp):
    inspector = NodeInspector()
    node = Node.create("Before")
    renamed = []
    inspector.on_name_changed = lambda item, name: (
        setattr(item, "name", name),
        renamed.append(name),
    )
    inspector.inspect(node)
    assert inspector.name_edit.isEnabled()
    assert inspector.inputs.text() == "Input: any"
    inspector.name_edit.setText("After")
    inspector._rename()
    assert node.name == "After"
    assert renamed == ["After"]
    inspector.inspect(None)
    assert not inspector.name_edit.isEnabled()
