from __future__ import annotations

import ast
import json
from pathlib import Path

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QDropEvent
from PySide6.QtTest import QTest

from shsb.core.graph import Connection, Node
from shsb.desktop.canvas import CanvasScene, CanvasView
from shsb.desktop.code_editor import CodeEditor, PythonHighlighter
from shsb.desktop.document_session import HybridDocumentSession, module_import_path
from shsb.desktop.main_window import MainWindow
from shsb.desktop.project_explorer import PROJECT_ITEM_MIME, ProjectExplorer


def make_project(root: Path):
    package = root / "src" / "lib"
    package.mkdir(parents=True)
    (root / "src" / "__init__.py").write_text("", encoding="utf-8")
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "math_ops.py").write_text(
        "def multiply(left: int, right: int = 2) -> int:\n    return left * right\n",
        encoding="utf-8",
    )
    (root / "src" / "main.py").write_text(
        "# Keep this hand-written module comment.\ndef main():\n    return 'original'\n",
        encoding="utf-8",
    )
    return root / "src" / "main.py", package / "math_ops.py"


def find_item(parent, label):
    for index in range(parent.childCount()):
        item = parent.child(index)
        if item.text(0) == label:
            return item
        found = find_item(item, label)
        if found is not None:
            return found
    return None


def test_code_editor_has_highlighter_line_numbers_and_completion(qapp, tmp_path):
    source = tmp_path / "sample.py"
    source.write_text("def sample():\n    return print('ok')\n", encoding="utf-8")
    editor = CodeEditor(source)
    editor.resize(800, 500)
    editor.show()
    qapp.processEvents()

    assert isinstance(editor.editor.highlighter, PythonHighlighter)
    assert len(editor.editor.highlighter.rules) > 20
    assert editor.editor.line_number_area_width() >= 14
    assert editor.editor.completer.model().stringList()
    editor.set_completions(["project_helper"])
    assert "project_helper" in editor.editor.completer.model().stringList()
    editor.editor.setPlainText("def example():\n    pr")
    editor.editor.moveCursor(editor.editor.textCursor().MoveOperation.End)
    editor.editor.show_completions()
    qapp.processEvents()
    assert editor.editor.completer.popup().isVisible()
    editor.close()


def test_project_explorer_custom_drag_payload_contains_function_signature(qapp, tmp_path):
    source = tmp_path / "functions.py"
    source.write_text("def calculate(a, b=3):\n    return a + b\n", encoding="utf-8")
    explorer = ProjectExplorer()
    explorer.set_project(tmp_path)
    file_item = explorer.topLevelItem(0).child(0)
    function_item = file_item.child(0)

    mime = explorer.mime_data_for_item(function_item)
    assert mime is not None
    assert mime.hasFormat(PROJECT_ITEM_MIME)
    payload = json.loads(bytes(mime.data(PROJECT_ITEM_MIME)).decode("utf-8"))
    assert payload["kind"] == "function"
    assert payload["name"] == "calculate"
    assert payload["args"] == ["a", "b"]


def test_python_file_and_functions_share_one_graph_and_source_document(qapp, tmp_path):
    source, _target = make_project(tmp_path)
    session = HybridDocumentSession(tmp_path, source)

    assert len(session.graph.nodes) == 2
    module = next(n for n in session.graph.nodes.values() if n.metadata["kind"] == "module")
    function = next(
        n for n in session.graph.nodes.values() if n.metadata["kind"] == "function_definition"
    )
    assert module.metadata["import_path"] == "main"
    assert function.metadata["signature"] == "main()"
    assert function.metadata["source_path"] == "src/main.py"

    original_id = function.id
    assert session.refresh_from_source(
        "def main():\n    return 1\n\ndef helper(value: str = 'x'):\n    return value\n"
    )
    assert session.graph.nodes[original_id].metadata["symbol"] == "main"
    assert any(n.metadata.get("symbol") == "helper" for n in session.graph.nodes.values())

    assert not session.refresh_from_source("def broken(:\n")
    assert session.last_parse_error is not None
    assert any(n.metadata.get("symbol") == "helper" for n in session.graph.nodes.values())


def test_import_path_for_src_layout_is_package_qualified(tmp_path):
    _source, target = make_project(tmp_path)
    assert module_import_path(tmp_path, target) == "lib.math_ops"


def test_dragged_function_becomes_real_import_reference_with_signature(qapp, tmp_path):
    source, target = make_project(tmp_path)
    session = HybridDocumentSession(tmp_path, source)
    reference = session.add_function_reference(target, "multiply", 500, 250)

    assert reference.metadata["import_path"] == "lib.math_ops"
    assert reference.metadata["signature"] == "multiply(left: int, right: int=2)"
    assert [pin.name for pin in reference.inputs] == ["left", "right"]

    value = Node.create("Five", 300, 250, "int")
    value.metadata = {"kind": "value", "expression": "5"}
    session.graph.add_node(value)
    session.graph.add_connection(Connection.create((value.id, "out"), (reference.id, "arg_0")))
    session.save_graph()

    restored = HybridDocumentSession(tmp_path, source)
    restored_reference = next(
        n for n in restored.graph.nodes.values() if n.metadata.get("kind") == "function_reference"
    )
    assert restored_reference.metadata["import_path"] == "lib.math_ops"
    assert restored_reference.metadata["parameters"] == ["left", "right"]


def test_apply_blueprint_to_code_preserves_manual_source_and_is_idempotent(qapp, tmp_path):
    source, target = make_project(tmp_path)
    session = HybridDocumentSession(tmp_path, source)
    function = next(
        n for n in session.graph.nodes.values() if n.metadata.get("kind") == "function_definition"
    )
    function.name = "entry_point"
    assert session.refresh_from_source(
        source.read_text(encoding="utf-8") + "# unrelated code edit\\n"
    )
    assert (
        next(
            node
            for node in session.graph.nodes.values()
            if node.metadata.get("kind") == "function_definition"
        ).name
        == "entry_point"
    )
    reference = session.add_function_reference(target, "multiply", 500, 250)
    session.add_file_reference(target, 650, 300)
    value = Node.create("Five", 300, 250, "int")
    value.metadata = {"kind": "value", "expression": "5"}
    session.graph.add_node(value)
    session.graph.add_connection(Connection.create((value.id, "out"), (reference.id, "arg_0")))

    output = session.apply_blueprint_to_source(source.read_text(encoding="utf-8"))
    assert "# Keep this hand-written module comment." in output
    assert "def entry_point():" in output
    assert "from lib.math_ops import multiply as __shsb_" + reference.id[:8] in output
    assert "__shsb_" + reference.id[:8] + "(left=5, right=2)" in output
    file_alias = next(
        node.id[:8]
        for node in session.graph.nodes.values()
        if node.metadata.get("kind") == "file_reference"
    )
    assert "import lib.math_ops as __shsb_" + file_alias in output
    assert output.count("# <shsb:generated-imports-and-calls>") == 1
    assert session.apply_blueprint_to_source(output) == output
    ast.parse(output)


def test_blueprint_application_refuses_invalid_source_without_destroying_text(qapp, tmp_path):
    source, target = make_project(tmp_path)
    session = HybridDocumentSession(tmp_path, source)
    session.add_function_reference(target, "multiply", 200, 100)
    invalid = "def broken(:\n"
    try:
        session.apply_blueprint_to_source(invalid)
    except ValueError as error:
        assert "syntax errors" in str(error)
    else:
        raise AssertionError("Invalid source must block synchronization")
    assert invalid == "def broken(:\n"


def test_canvas_accepts_real_project_function_drop_and_tracks_document(qapp, tmp_path):
    source, target = make_project(tmp_path)
    session = HybridDocumentSession(tmp_path, source)
    view = CanvasView(CanvasScene(session.graph), session=session)
    view.resize(900, 650)
    view.show()
    qapp.processEvents()

    explorer = ProjectExplorer()
    explorer.set_project(tmp_path)
    src_item = find_item(explorer.topLevelItem(0), "math_ops.py")
    function_item = src_item.child(0)
    mime = explorer.mime_data_for_item(function_item)
    event = QDropEvent(
        QPointF(380, 260),
        Qt.DropAction.CopyAction,
        mime,
        Qt.MouseButton.LeftButton,
        Qt.KeyboardModifier.NoModifier,
    )
    view.dropEvent(event)
    qapp.processEvents()

    references = [
        node
        for node in session.graph.nodes.values()
        if node.metadata.get("kind") == "function_reference"
    ]
    assert len(references) == 1
    assert references[0].metadata["import_path"] == "lib.math_ops"
    assert event.isAccepted()
    assert view.canvas_scene.undo()
    assert not any(
        node.metadata.get("kind") == "function_reference" for node in session.graph.nodes.values()
    )
    view.close()


def test_canvas_node_search_and_minimap_are_interactive(qapp):
    scene = CanvasScene()
    target = scene.add_node(QPointF(100, 100), "FindMe", "int")
    scene.add_node(QPointF(500, 400), "Other", "str")
    view = CanvasView(scene)
    view.resize(900, 650)
    view.show()
    qapp.processEvents()

    assert view.minimap.isVisible()
    view.show_node_search()
    view.search_overlay.setText("FindMe")
    QTest.keyClick(view.search_overlay, Qt.Key.Key_Return)
    qapp.processEvents()
    assert scene.node_items[target.id].isSelected()
    view.close()


def test_main_window_opens_multiple_code_and_blueprint_document_pairs(qapp, tmp_path):
    first, second = make_project(tmp_path)
    window = MainWindow()
    window.open_source_file(first)
    window.open_source_file(second)
    qapp.processEvents()

    assert len(window.sessions) == 2
    assert str(first.resolve()) in window.editors
    assert str(first.resolve()) in window.graph_views
    assert str(second.resolve()) in window.editors
    assert str(second.resolve()) in window.graph_views
    assert window.workspace.count() == 5

    code_editor = window.editors[str(first.resolve())]
    code_editor.editor.setPlainText(
        "def main():\n    return 2\n\ndef newly_added():\n    return 3\n"
    )
    timer = window._sync_timers[str(first.resolve())]
    timer.stop()
    window._sync_code_to_graph(
        window.sessions[str(first.resolve())],
        code_editor,
        window.graph_views[str(first.resolve())],
    )
    assert any(
        node.metadata.get("symbol") == "newly_added"
        for node in window.sessions[str(first.resolve())].graph.nodes.values()
    )
    window.close()


def test_canvas_context_menu_actions_are_wired(qapp):
    scene = CanvasScene()
    node = scene.add_node(QPointF(100, 100), "ContextTarget")
    view = CanvasView(scene)
    view.resize(900, 650)
    view.show()
    qapp.processEvents()

    menu = view.build_context_menu(scene.node_items[node.id], QPointF(220, 220))
    actions = {action.text(): action for action in menu.actions()}
    assert {"Add Node", "Delete Selected", "Group Selected", "Frame All Nodes"}.issubset(actions)
    actions["Add Node"].trigger()
    assert len(scene.graph.nodes) == 2
    scene.node_items[node.id].setSelected(True)
    actions["Delete Selected"].trigger()
    assert node.id not in scene.graph.nodes
    menu.deleteLater()
    view.close()


def test_file_and_function_nodes_are_persisted_in_same_sidecar(qapp, tmp_path):
    source, target = make_project(tmp_path)
    session = HybridDocumentSession(tmp_path, source)
    module = session.add_file_reference(target, 400, 200)
    function = session.add_function_reference(target, "multiply", 600, 200)
    session.save_graph()

    restored = HybridDocumentSession(tmp_path, source)
    restored_kinds = {node.metadata.get("kind") for node in restored.graph.nodes.values()}
    assert {"module", "file_reference", "function_reference", "function_definition"}.issubset(
        restored_kinds
    )
    assert any(node.id == module.id for node in restored.graph.nodes.values())
    assert any(node.id == function.id for node in restored.graph.nodes.values())


def test_closing_either_document_view_closes_its_pair_and_session(qapp, tmp_path):
    first, second = make_project(tmp_path)
    window = MainWindow()
    window.open_source_file(first)
    window.open_source_file(second)

    first_key = str(first.resolve())
    code_tab = window.editors[first_key]
    index = window.workspace.indexOf(code_tab)
    window.workspace.close_tab(index)
    qapp.processEvents()

    assert first_key not in window.sessions
    assert first_key not in window.editors
    assert first_key not in window.graph_views
    assert len(window.sessions) == 1
    assert window.workspace.count() == 3
    window.close()
