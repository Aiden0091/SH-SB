from PySide6.QtCore import QPointF
from PySide6.QtWidgets import QDockWidget, QGraphicsTextItem

from shsb.desktop.canvas import CanvasView
from shsb.desktop.main_window import MainWindow
from shsb.desktop.theme import ThemeManager


def test_desktop_shell_starts_on_welcome_and_opens_blueprint(qapp):
    window = MainWindow()
    assert window.workspace.count() == 1
    assert window.workspace.currentWidget() is window.welcome_page
    assert window.welcome_page.recent_projects is not None
    assert window.sidebar_dock is not None
    assert window.node_palette_dock is not None
    assert window.node_palette.count() >= 5
    assert window.properties_dock is not None
    assert window.console_dock is not None
    assert all(
        dock.isHidden()
        for dock in (
            window.project_dock,
            window.palette_dock,
            window.properties_dock,
            window.console_dock,
        )
    )
    assert window.main_toolbar.isHidden()
    assert window.statusBar().isHidden()
    assert window.workspace.tabBar().isHidden()

    for dock in (
        window.project_dock,
        window.palette_dock,
        window.properties_dock,
        window.console_dock,
    ):
        features = dock.features()
        assert features & QDockWidget.DockWidgetFeature.DockWidgetMovable
        assert features & QDockWidget.DockWidgetFeature.DockWidgetFloatable
        assert features & QDockWidget.DockWidgetFeature.DockWidgetClosable

    view = window.new_blueprint()
    assert all(
        not dock.isHidden()
        for dock in (
            window.project_dock,
            window.palette_dock,
            window.properties_dock,
            window.console_dock,
        )
    )
    assert not window.main_toolbar.isHidden()
    assert not window.workspace.tabBar().isHidden()
    node = view.canvas_scene.add_node(name="Visible node", data_type="str")
    assert node.id in view.canvas_scene.graph.nodes
    rendered = view.canvas_scene.node_items[node.id]
    assert rendered.title_item.toPlainText() == "Visible node"
    assert rendered.shape().contains(QPointF(130, 55))
    assert "Input" in rendered.pin_labels["in"].toPlainText()
    assert "str" in rendered.pin_labels["in"].toPlainText()
    assert "Output" in rendered.pin_labels["out"].toPlainText()
    assert "str" in rendered.pin_labels["out"].toPlainText()
    assert isinstance(rendered.title_item, QGraphicsTextItem)
    assert any(pin.data_type == "exec" for pin in node.inputs)
    assert any(pin.data_type == "exec" for pin in node.outputs)
    window.close()


def test_project_open_switches_welcome_to_project_context(qapp, tmp_path, monkeypatch):
    window = MainWindow()
    window.open_project_path(tmp_path)
    assert window.project_root == tmp_path.resolve()
    assert window.workspace.currentWidget() is not window.welcome_page
    assert isinstance(window.workspace.currentWidget(), CanvasView)
    assert (
        window.workspace.tabText(window.workspace.currentIndex()) == tmp_path.name + " • Workspace"
    )
    assert all(not dock.isHidden() for dock in window._workspace_docks())
    assert not window.main_toolbar.isHidden()
    assert any(
        window.welcome_page.recent_projects.item(index).data(256) == str(tmp_path.resolve())
        for index in range(window.welcome_page.recent_projects.count())
    )

    # The toolbar action uses the same project-open path and must not return to Welcome.
    second = tmp_path / "second-project"
    second.mkdir()
    monkeypatch.setattr(
        "shsb.desktop.main_window.QFileDialog.getExistingDirectory",
        lambda *_args: str(second),
    )
    window.workspace.setCurrentWidget(window.welcome_page)
    window.main_toolbar.actions()[0].trigger()
    assert window.project_root == second.resolve()
    assert window.workspace.currentWidget() is not window.welcome_page
    window.close()


def test_paired_code_and_blueprint_views_switch_in_both_directions(qapp, tmp_path):
    source = tmp_path / "main.py"
    source.write_text("def main() -> int:\\n    return 1\\n", encoding="utf-8")
    window = MainWindow()
    window.open_project_path(tmp_path)
    window.open_source_file(source)

    key = str(source.resolve())
    editor = window.editors[key]
    blueprint = window.graph_views[key]
    assert window.workspace.currentWidget() is editor

    window.show_blueprint_view()
    assert window.workspace.currentWidget() is blueprint
    window.show_code_view()
    assert window.workspace.currentWidget() is editor
    window.close()


def test_standalone_blueprint_switches_to_python_snapshot_and_back(qapp):
    window = MainWindow()
    view = window.new_blueprint()
    view.canvas_scene.add_node(name="Snapshot Node", data_type="int")

    window.show_code_view()
    preview = window.workspace.currentWidget()
    assert preview.objectName() == "graph_python_snapshot"
    assert preview.isReadOnly()
    assert "GRAPH_SPEC" in preview.toPlainText()
    assert "Snapshot Node" in preview.toPlainText()

    window.show_blueprint_view()
    assert window.workspace.currentWidget() is view
    window.close()


def test_theme_switch(qapp):
    ThemeManager.apply(qapp, "light")
    ThemeManager.apply(qapp, "dark")
    assert qapp.styleSheet()



def test_canvas_overlays_stay_pinned_when_canvas_scrolls_and_resizes(qapp):
    view = CanvasView()
    view.resize(900, 650)
    view.show()
    qapp.processEvents()

    assert view.minimap.parentWidget() is view
    assert view.search_overlay.parentWidget() is view
    initial_minimap_position = view.minimap.pos()
    initial_search_position = view.search_overlay.pos()

    view.horizontalScrollBar().setValue(view.horizontalScrollBar().maximum())
    view.verticalScrollBar().setValue(view.verticalScrollBar().maximum())
    qapp.processEvents()

    assert view.minimap.pos() == initial_minimap_position
    assert view.search_overlay.pos() == initial_search_position

    view.resize(1100, 760)
    qapp.processEvents()
    viewport_rect = view.viewport().geometry()
    assert (
        view.minimap.x() == viewport_rect.x() + viewport_rect.width() - view.minimap.width() - 12
    )
    assert (
        view.minimap.y() == viewport_rect.y() + viewport_rect.height() - view.minimap.height() - 12
    )
    assert view.minimap.pos() != initial_minimap_position
    view.close()
