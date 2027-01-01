from PySide6.QtWidgets import QDockWidget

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
    node = view.canvas_scene.add_node()
    assert node.id in view.canvas_scene.graph.nodes
    assert any(pin.data_type == "exec" for pin in node.inputs)
    assert any(pin.data_type == "exec" for pin in node.outputs)
    window.close()


def test_project_open_switches_welcome_to_project_context(qapp, tmp_path):
    window = MainWindow()
    window.open_project_path(tmp_path)
    assert window.project_root == tmp_path.resolve()
    assert window.workspace.currentWidget() is window.welcome_page
    assert window.welcome_page.recent_projects.count() == 1
    window.close()


def test_theme_switch(qapp):
    ThemeManager.apply(qapp, "light")
    ThemeManager.apply(qapp, "dark")
    assert qapp.styleSheet()
