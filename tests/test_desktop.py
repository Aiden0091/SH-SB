from shsb.desktop.main_window import MainWindow
from shsb.desktop.theme import ThemeManager


def test_desktop_shell_and_canvas(qapp):
    window = MainWindow()
    assert window.workspace.count() == 1
    assert window.sidebar_dock is not None
    assert window.node_palette_dock is not None
    assert window.node_palette.count() >= 5
    assert window.properties_dock is not None
    assert window.console_dock is not None
    node = window.workspace.current_canvas().canvas_scene.add_node()
    assert node.id in window.workspace.current_canvas().canvas_scene.graph.nodes
    window.close()


def test_theme_switch(qapp):
    ThemeManager.apply(qapp, "light")
    ThemeManager.apply(qapp, "dark")
    assert qapp.styleSheet()
