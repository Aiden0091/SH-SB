from __future__ import annotations

import pytest
from PySide6.QtCore import QSettings, Qt

from shsb.core.graph import (
    Connection,
    Graph,
    GraphStore,
    GraphValidationError,
    Node,
    Pin,
    PinDirection,
)
from shsb.desktop.canvas import CanvasScene
from shsb.desktop.graph_export import graph_from_python_snapshot, graph_to_python_snapshot
from shsb.desktop.main_window import MainWindow
from shsb.desktop.project_explorer import ProjectExplorer
from shsb.desktop.welcome import WelcomePage


def _find_item(parent, name):
    for index in range(parent.childCount()):
        item = parent.child(index)
        if item.text(0) == name:
            return item
        nested = _find_item(item, name)
        if nested is not None:
            return nested
    return None


def test_project_explorer_can_create_rename_and_delete_project_items(qapp, tmp_path):
    explorer = ProjectExplorer()
    explorer.set_project(tmp_path)

    folder = explorer.create_folder("src")
    assert folder.is_dir()

    folder_item = _find_item(explorer.topLevelItem(0), "src")
    assert folder_item is not None
    explorer.setCurrentItem(folder_item)
    source = explorer.create_file("main.py")
    assert source.is_file()

    file_item = _find_item(explorer.topLevelItem(0), "main.py")
    assert file_item is not None
    explorer.setCurrentItem(file_item)
    renamed = explorer.rename_selected("app.py")
    assert renamed.name == "app.py"
    assert renamed.is_file()

    renamed_item = _find_item(explorer.topLevelItem(0), "app.py")
    assert renamed_item is not None
    explorer.setCurrentItem(renamed_item)
    deleted = explorer.delete_selected()
    assert deleted == renamed
    assert not renamed.exists()

    folder_item = _find_item(explorer.topLevelItem(0), "src")
    assert folder_item is not None
    explorer.setCurrentItem(folder_item)
    deleted_folder = explorer.delete_selected()
    assert deleted_folder == folder
    assert not folder.exists()

    explorer.setCurrentItem(explorer.topLevelItem(0))
    with pytest.raises(ValueError, match="project root"):
        explorer.delete_selected()
    assert tmp_path.is_dir()


def test_project_explorer_blocks_mutation_when_document_is_open(qapp, tmp_path):
    explorer = ProjectExplorer()
    explorer.set_project(tmp_path)
    source = explorer.create_file("main.py")
    explorer.can_mutate_path = lambda path: path != source

    source_item = _find_item(explorer.topLevelItem(0), "main.py")
    assert source_item is not None
    explorer.setCurrentItem(source_item)
    with pytest.raises(ValueError, match="Close documents"):
        explorer.rename_selected("renamed.py")
    with pytest.raises(ValueError, match="Close documents"):
        explorer.delete_selected()
    assert source.is_file()


def test_project_explorer_rejects_path_traversal(qapp, tmp_path):
    explorer = ProjectExplorer()
    explorer.set_project(tmp_path)
    with pytest.raises(ValueError, match="simple file"):
        explorer.create_file("../outside.py")
    with pytest.raises(ValueError, match="simple file"):
        explorer.create_folder("..")


def test_welcome_is_full_workspace_and_restores_editor_panels(qapp):
    window = MainWindow()
    assert window.workspace.currentWidget() is window.welcome_page
    assert window.workspace.tabBar().isHidden()
    assert window.main_toolbar.isHidden()
    assert window.statusBar().isHidden()
    assert all(dock.isHidden() for dock in window._workspace_docks())

    window.new_blueprint()
    assert not window.workspace.tabBar().isHidden()
    assert not window.main_toolbar.isHidden()
    assert all(not dock.isHidden() for dock in window._workspace_docks())

    window.workspace.setCurrentWidget(window.welcome_page)
    assert window.main_toolbar.isHidden()
    assert all(dock.isHidden() for dock in window._workspace_docks())
    window.close()


def test_closing_from_welcome_preserves_editor_dock_layout(qapp):
    window = MainWindow()
    window.new_blueprint()
    for dock in window._workspace_docks():
        dock.show()

    window.workspace.setCurrentWidget(window.welcome_page)
    window.close()

    restored = MainWindow()
    restored.new_blueprint()
    assert all(not dock.isHidden() for dock in restored._workspace_docks())
    assert not restored.main_toolbar.isHidden()
    restored.close()


def test_legacy_hidden_dock_layout_is_migrated_to_visible_editor_defaults(qapp, tmp_path):
    settings = QSettings(str(tmp_path / "legacy-layout.ini"), QSettings.Format.IniFormat)
    settings.setValue("window/layout_version", 1)
    settings.setValue("window/state", b"legacy-hidden-dock-state")

    window = MainWindow(settings=settings)
    window.new_blueprint()

    assert settings.value("window/layout_version", type=int) == MainWindow.WINDOW_LAYOUT_VERSION
    assert settings.value("window/state") is not None
    assert all(not dock.isHidden() for dock in window._workspace_docks())
    assert not window.main_toolbar.isHidden()
    window.close()


def test_welcome_page_persists_recent_projects(qapp, tmp_path, monkeypatch):
    settings = QSettings(str(tmp_path / "welcome.ini"), QSettings.Format.IniFormat)
    monkeypatch.setattr(WelcomePage, "_settings", staticmethod(lambda: settings))

    first = tmp_path / "first"
    second = tmp_path / "second"
    first.mkdir()
    second.mkdir()
    page = WelcomePage()
    page.add_recent_project(first)
    page.add_recent_project(second)
    page.add_recent_project(first)

    assert page.recent_projects.count() == 2
    assert page.recent_projects.item(0).data(Qt.ItemDataRole.UserRole) == str(first.resolve())
    assert page.recent_projects.item(1).data(Qt.ItemDataRole.UserRole) == str(second.resolve())


def test_exec_and_data_pins_are_distinct_graph_types():
    graph = Graph()
    source = Node.create("Source", data_type="any")
    target = Node.create("Target", data_type="any")
    source.outputs.insert(0, Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"))
    target.inputs.insert(0, Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"))
    graph.add_node(source)
    graph.add_node(target)

    graph.add_connection(Connection.create((source.id, "exec_out"), (target.id, "exec_in")))
    with pytest.raises(GraphValidationError, match="Incompatible pin types"):
        graph.add_connection(Connection.create((source.id, "exec_out"), (target.id, "in")))
    with pytest.raises(GraphValidationError, match="Incompatible pin types"):
        graph.add_connection(Connection.create((source.id, "out"), (target.id, "exec_in")))

    int_source = Node.create("Integer source", data_type="int")
    int_target = Node.create("Integer target", data_type="int")
    float_target = Node.create("Float target", data_type="float")
    graph.add_node(int_source)
    graph.add_node(int_target)
    graph.add_node(float_target)
    graph.add_connection(Connection.create((int_source.id, "out"), (int_target.id, "in")))
    graph.add_connection(Connection.create((int_source.id, "out"), (float_target.id, "in")))
    graph.add_connection(Connection.create((int_source.id, "out"), (target.id, "in")))
    assert graph.validate() == []


def test_blueprint_node_card_renders_name_type_and_execution_lane():
    scene = CanvasScene()
    node = scene.add_node(name="Named calculation", data_type="int")
    item = scene.node_items[node.id]

    assert item.title_item.toPlainText() == "Named calculation"
    assert item.type_item.toPlainText() == "INT"
    assert item.rect().width() > 200
    assert item.rect().height() > 80
    assert item.pins["exec_in"].y() == item.pins["exec_out"].y()
    assert "in" in item.pins
    assert "out" in item.pins


def test_legacy_json_graph_gets_execution_pins_when_opened(qapp, tmp_path):
    graph = Graph()
    node = Node.create("Legacy node", data_type="int")
    graph.add_node(node)
    graph_path = tmp_path / "legacy.json"
    GraphStore.save(graph, graph_path)

    restored = GraphStore.load(graph_path)
    assert all(pin.data_type != "exec" for pin in restored.nodes[node.id].inputs)

    scene = CanvasScene(restored)
    migrated = scene.graph.nodes[node.id]
    assert migrated.inputs[0].id == "exec_in"
    assert migrated.outputs[0].id == "exec_out"
    assert scene.graph.validate() == []


def test_python_snapshot_round_trip_is_structural_and_safe(tmp_path):
    scene = CanvasScene()
    first = scene.add_node(name="Integer", data_type="int")
    second = scene.add_node(name="Result", data_type="int")
    scene.connect_pins((first.id, "out"), (second.id, "in"))

    sentinel = tmp_path / "must_not_be_created.txt"
    source = graph_to_python_snapshot(scene.graph)
    source += (
        "\nfrom pathlib import Path\n"
        f"Path({str(sentinel)!r}).write_text('executed', encoding='utf-8')\n"
    )
    restored = graph_from_python_snapshot(source)
    assert restored.to_dict() == scene.graph.to_dict()
    assert not sentinel.exists()


def test_python_snapshot_import_rejects_untrusted_non_snapshot_file():
    with pytest.raises(ValueError, match="not an SH-SB"):
        graph_from_python_snapshot("import os\nos.system('echo unsafe')\n")


def test_main_window_opens_json_backup_as_blueprint(qapp, tmp_path):
    graph = Graph()
    node = Node.create("From JSON", data_type="int")
    graph.add_node(node)
    backup = tmp_path / "backup.json"
    GraphStore.save(graph, backup)

    window = MainWindow()
    window.open_source_file(backup)
    view = window.workspace.current_canvas()
    assert view is not None
    assert "From JSON" in [item.name for item in view.canvas_scene.graph.nodes.values()]
    assert view.canvas_scene.graph.nodes[node.id].inputs[0].id == "exec_in"
    window.close()


def test_main_window_opens_python_snapshot_as_blueprint_without_execution(qapp, tmp_path):
    window = MainWindow()
    scene = CanvasScene()
    scene.add_node(name="From snapshot", data_type="str")
    snapshot_path = tmp_path / "backup.py"
    snapshot_path.write_text(graph_to_python_snapshot(scene.graph), encoding="utf-8")

    window.open_source_file(snapshot_path)
    assert window.workspace.current_canvas() is not None
    assert any(
        value.name == "From snapshot"
        for value in window.workspace.current_canvas().canvas_scene.graph.nodes.values()
    )
    window.close()
