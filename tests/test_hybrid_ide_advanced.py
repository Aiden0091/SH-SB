from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QDropEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QMessageBox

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
    assert [pin.name for pin in reference.inputs if pin.data_type != "exec"] == ["left", "right"]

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
    assert "__shsb_" + reference.id[:8] + "(left=5)" in output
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
    assert window._save_editor(code_editor)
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


def test_source_refresh_preserves_user_nodes_and_valid_connections(qapp, tmp_path):
    source, _target = make_project(tmp_path)
    source.write_text("def main(value: int):\n    return value\n", encoding="utf-8")
    session = HybridDocumentSession(tmp_path, source)
    definition = next(
        node
        for node in session.graph.nodes.values()
        if node.metadata.get("kind") == "function_definition"
    )
    value = Node.create("User value", 120, 300, "int")
    value.metadata = {"kind": "value", "expression": "42"}
    session.commands.execute(lambda graph: graph.add_node(value))
    edge = Connection.create((value.id, "out"), (definition.id, "arg_0"))
    session.commands.execute(lambda graph: graph.add_connection(edge))

    assert session.refresh_from_source(
        source.read_text(encoding="utf-8") + "\n# unrelated source edit\n"
    )

    assert value.id in session.graph.nodes
    assert edge.id in session.graph.connections
    assert session.graph.validate() == []


def test_source_refresh_drops_connection_when_parameter_identity_changes(qapp, tmp_path):
    source, _target = make_project(tmp_path)
    source.write_text("def main(left: int):\n    return left\n", encoding="utf-8")
    session = HybridDocumentSession(tmp_path, source)
    definition = next(
        node
        for node in session.graph.nodes.values()
        if node.metadata.get("kind") == "function_definition"
    )
    value = Node.create("User value", 120, 300, "any")
    value.metadata = {"kind": "value", "expression": "42"}
    session.graph.add_node(value)
    edge = Connection.create((value.id, "out"), (definition.id, "arg_0"))
    session.graph.add_connection(edge)

    assert session.refresh_from_source("def main(right: int):\n    return right\n")

    assert value.id in session.graph.nodes
    assert edge.id not in session.graph.connections
    assert any("parameter identity changed" in warning for warning in session.last_sync_warnings)
    assert session.graph.validate() == []


def test_external_function_signature_refresh_updates_callable_pins(qapp, tmp_path):
    source, target = make_project(tmp_path)
    session = HybridDocumentSession(tmp_path, source)
    reference = session.add_function_reference(target, "multiply", 450, 220)

    target.write_text(
        "def multiply(left: float, right: int = 2, scale: int = 1):\n"
        "    return left * right * scale\n",
        encoding="utf-8",
    )
    assert session.refresh_from_source(source.read_text(encoding="utf-8"))

    refreshed = session.graph.nodes[reference.id]
    assert [pin.name for pin in refreshed.inputs if pin.data_type != "exec"] == [
        "left",
        "right",
        "scale",
    ]
    assert refreshed.metadata["parameters"] == ["left", "right", "scale"]
    assert refreshed.metadata["signature"] == "multiply(left: float, right: int=2, scale: int=1)"


def test_blueprint_generation_preserves_crlf_and_python_parameter_kinds(qapp, tmp_path):
    source, _target = make_project(tmp_path)
    source.write_bytes(b"# preserve this CRLF file\r\ndef main():\r\n    return None\r\n")
    target = tmp_path / "src" / "lib" / "variadic.py"
    target.write_text(
        "def render(path: str, /, mode: str = 'w', *parts: int, "
        "dry_run: bool = False, **options: object):\n    return path\n",
        encoding="utf-8",
    )
    session = HybridDocumentSession(tmp_path, source)
    reference = session.add_function_reference(target, "render", 500, 250)

    assert reference.metadata["signature"] == (
        "render(path: str, /, mode: str='w', *parts: int, dry_run: bool=False, **options: object)"
    )
    expressions = {
        "path": "'/tmp/out.txt'",
        "parts": "(1, 2)",
        "dry_run": "True",
        "options": "{'verbose': True}",
    }
    for index, pin in enumerate(pin for pin in reference.inputs if pin.data_type != "exec"):
        if pin.name not in expressions:
            continue
        value = Node.create(pin.name, 100 + index * 40, 400, pin.data_type)
        value.metadata = {"kind": "value", "expression": expressions[pin.name]}
        session.graph.add_node(value)
        session.graph.add_connection(
            Connection.create((value.id, "out"), (reference.id, "arg_" + str(index)))
        )

    original = source.read_bytes().decode("utf-8")
    generated = session.apply_blueprint_to_source(original)

    assert "\r\n" in generated
    assert "\n" not in generated.replace("\r\n", "")
    assert "*(1, 2)" in generated
    assert "dry_run=True" in generated
    assert "**{'verbose': True}" in generated
    ast.parse(generated)


def test_non_python_file_reference_generates_path_asset_not_fake_import(qapp, tmp_path):
    source, _target = make_project(tmp_path)
    asset = tmp_path / "assets" / "settings.json"
    asset.parent.mkdir()
    asset.write_text('{"theme": "dark"}', encoding="utf-8")
    session = HybridDocumentSession(tmp_path, source)
    reference = session.add_file_reference(asset, 300, 220)

    generated = session.apply_blueprint_to_source(source.read_text(encoding="utf-8"))

    assert reference.metadata["node_type"] == "asset"
    assert "from pathlib import Path" in generated
    assert "Path(__file__).resolve().parent" in generated
    assert "import assets.settings" not in generated
    ast.parse(generated)


def test_code_editor_save_preserves_windows_line_endings(qapp, tmp_path):
    source = tmp_path / "windows_lines.py"
    source.write_bytes(b"value = 1\r\n")
    editor = CodeEditor(source)
    editor.editor.setPlainText("value = 2\n")
    editor.save()

    saved = source.read_bytes()
    assert b"\r\n" in saved
    assert b"\n" not in saved.replace(b"\r\n", b"")
    assert saved == b"value = 2\r\n"
    editor.close()


def test_closing_modified_document_saves_source_and_refreshes_sidecar(qapp, tmp_path, monkeypatch):
    source, _target = make_project(tmp_path)
    window = MainWindow()
    window.open_source_file(source)
    key = str(source.resolve())
    editor = window.editors[key]
    session = window.sessions[key]
    editor.editor.setPlainText("def main(value: int = 7):\n    return value\n")
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Save,
    )

    window.workspace.close_tab(window.workspace.indexOf(editor))
    qapp.processEvents()

    assert source.read_text(encoding="utf-8") == "def main(value: int = 7):\n    return value\n"
    assert key not in window.sessions
    assert session.sidecar_path.is_file()
    window.close()


def test_project_explorer_does_not_follow_symlink_directory_cycles(qapp, tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    (root / "main.py").write_text("def main():\n    pass\n", encoding="utf-8")
    try:
        (root / "loop").symlink_to(root, target_is_directory=True)
    except (OSError, NotImplementedError):
        return

    explorer = ProjectExplorer()
    explorer.set_project(root)

    assert explorer.topLevelItem(0).childCount() == 1
    assert explorer.topLevelItem(0).child(0).text(0) == "main.py"


def test_saving_referenced_module_refreshes_open_dependent_blueprints(qapp, tmp_path):
    source, target = make_project(tmp_path)
    window = MainWindow()
    window.open_source_file(source)
    window.open_source_file(target)
    source_key = str(source.resolve())
    target_key = str(target.resolve())
    session = window.sessions[source_key]
    reference = session.add_function_reference(target, "multiply", 500, 250)
    session.save_graph()

    target_editor = window.editors[target_key]
    target_editor.editor.setPlainText(
        "def multiply(left: int, right: int = 2, scale: int = 3):\n"
        "    return left * right * scale\n"
    )
    assert window._save_editor(target_editor)

    refreshed = session.graph.nodes[reference.id]
    assert [pin.name for pin in refreshed.inputs if pin.data_type != "exec"] == [
        "left",
        "right",
        "scale",
    ]
    assert refreshed.metadata["signature"] == "multiply(left: int, right: int=2, scale: int=3)"
    assert session.sidecar_path.is_file()
    window.close()


def test_apply_blueprint_blocks_stale_external_function_signature(qapp, tmp_path):
    source, target = make_project(tmp_path)
    session = HybridDocumentSession(tmp_path, source)
    session.add_function_reference(target, "multiply", 500, 250)
    original_source = source.read_text(encoding="utf-8")

    target.write_text(
        "def multiply(left: int, right: int = 2, scale: int = 3):\n"
        "    return left * right * scale\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="signature.*changed"):
        session.apply_blueprint_to_source(original_source)
    assert source.read_text(encoding="utf-8") == original_source


def test_discarding_modified_document_reloads_disk_source_before_closing(
    qapp, tmp_path, monkeypatch
):
    source, _target = make_project(tmp_path)
    original_source = source.read_text(encoding="utf-8")
    window = MainWindow()
    window.open_source_file(source)
    key = str(source.resolve())
    editor = window.editors[key]
    editor.editor.setPlainText("def main():\n    return 'unsaved'\n")
    timer = window._sync_timers[key]
    timer.stop()
    monkeypatch.setattr(
        QMessageBox,
        "question",
        lambda *args, **kwargs: QMessageBox.StandardButton.Discard,
    )

    window.workspace.close_tab(window.workspace.indexOf(editor))
    qapp.processEvents()

    assert source.read_text(encoding="utf-8") == original_source
    assert key not in window.sessions
    window.close()


def test_inspector_binding_follows_active_workspace_scene_without_stale_slots(qapp, tmp_path):
    window = MainWindow()
    first_view = window.new_blueprint()
    assert first_view is not None
    first_scene = first_view.canvas_scene
    assert window._inspector_scene is first_scene

    first_node = first_scene.add_node(QPointF(100, 120), "First workspace node")
    first_scene.node_items[first_node.id].setSelected(True)
    qapp.processEvents()
    assert window.properties.title.text() == "First workspace node"

    second_view = window.workspace.new_workspace()
    second_scene = second_view.canvas_scene
    qapp.processEvents()
    assert window._inspector_scene is second_scene

    second_node = second_scene.add_node(QPointF(200, 180), "Second workspace node")
    second_scene.node_items[second_node.id].setSelected(True)
    qapp.processEvents()
    assert window.properties.title.text() == "Second workspace node"

    window.workspace.setCurrentWidget(first_view)
    qapp.processEvents()
    assert window._inspector_scene is first_scene
    assert window.properties.title.text() == "First workspace node"

    window.workspace.setCurrentWidget(second_view)
    qapp.processEvents()
    assert window._inspector_scene is second_scene
    assert window.properties.title.text() == "Second workspace node"
    window.close()
