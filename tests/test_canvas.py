import pytest
from PySide6 import QtCore
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest

from shsb.core.graph import GraphValidationError, Node, Pin, PinDirection
from shsb.desktop.canvas import CanvasScene, CanvasView


def test_canvas_connection_creation_and_undo_redo(qapp):
    scene = CanvasScene()
    source = scene.add_node(QPointF(0, 0))
    target = scene.add_node(QPointF(320, 0))

    scene.connect_pins((source.id, "out"), (target.id, "in"))
    assert len(scene.graph.connections) == 1
    assert len(scene.connection_items) == 1

    assert scene.undo()
    assert scene.graph.connections == {}
    assert scene.redo()
    assert len(scene.graph.connections) == 1


def test_canvas_reversed_pin_selection_is_normalized(qapp):
    scene = CanvasScene()
    source = scene.add_node()
    target = scene.add_node(QPointF(300, 0))

    scene.connect_pins((target.id, "in"), (source.id, "out"))

    edge = next(iter(scene.graph.connections.values()))
    assert edge.source_node_id == source.id
    assert edge.target_node_id == target.id


def test_canvas_rejects_execution_to_data_connection_without_corrupting_history(qapp):
    scene = CanvasScene()
    source = Node.create("Integer", data_type="int")
    target = Node.create("Text", data_type="str")
    source.outputs.insert(0, Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"))
    target.inputs.insert(0, Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"))
    scene.graph.add_node(source)
    scene.graph.add_node(target)
    scene.rebuild()

    before = scene.graph.to_dict()
    with pytest.raises(GraphValidationError, match="Incompatible pin types"):
        scene.connect_pins((source.id, "exec_out"), (target.id, "in"))

    assert scene.graph.to_dict() == before
    assert not scene.undo()


def test_canvas_node_move_is_undoable_and_redoable(qapp):
    scene = CanvasScene()
    node = scene.add_node(QPointF(10, 20))
    item = scene.node_items[node.id]
    original = item.pos()

    item.setPos(140, 260)
    scene.commit_positions({node.id: original})
    assert (scene.graph.nodes[node.id].x, scene.graph.nodes[node.id].y) == (140, 260)

    assert scene.undo()
    assert (scene.graph.nodes[node.id].x, scene.graph.nodes[node.id].y) == (10, 20)
    assert scene.redo()
    assert (scene.graph.nodes[node.id].x, scene.graph.nodes[node.id].y) == (140, 260)


def test_canvas_group_and_delete_selected_nodes(qapp):
    scene = CanvasScene()
    first = scene.add_node()
    second = scene.add_node(QPointF(300, 0))
    scene.node_items[first.id].setSelected(True)
    scene.node_items[second.id].setSelected(True)

    assert scene.group_selected()
    assert first.id in scene.graph.nodes
    assert scene.graph.nodes[first.id].group_id is not None
    assert len(scene.graph.groups) == 1

    assert scene.undo()
    assert scene.graph.groups == {}
    assert scene.redo()
    assert len(scene.graph.groups) == 1

    scene.node_items[first.id].setSelected(True)
    assert scene.delete_selected() == 1
    assert first.id not in scene.graph.nodes
    assert scene.graph.validate() == []


def test_canvas_view_pin_clicks_create_connection_and_shortcuts_undo(qapp):
    scene = CanvasScene()
    source = scene.add_node(QPointF(0, 0))
    target = scene.add_node(QPointF(300, 0))
    view = CanvasView(scene)
    view.resize(900, 650)
    view.show()
    view.setFocus()
    qapp.processEvents()

    source_pin = view.mapFromScene(scene.node_items[source.id].pin_position("out"))
    target_pin = view.mapFromScene(scene.node_items[target.id].pin_position("in"))
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=source_pin)
    QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=target_pin)
    qapp.processEvents()

    assert len(scene.graph.connections) == 1
    QTest.keyClick(view, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
    qapp.processEvents()
    assert scene.graph.connections == {}
    view.close()


def test_canvas_view_zoom_transform(qapp):
    view = CanvasView()
    original_scale = view.transform().m11()
    view.scale(1.15, 1.15)
    assert view.transform().m11() > original_scale


def test_canvas_mouse_drag_updates_node_and_supports_undo(qapp):
    scene = CanvasScene()
    node = scene.add_node(QPointF(100, 100))
    view = CanvasView(scene)
    view.resize(900, 650)
    view.show()
    qapp.processEvents()

    initial = scene.graph.nodes[node.id]
    initial_position = QPointF(initial.x, initial.y)
    drag_start = view.mapFromScene(scene.node_items[node.id].mapToScene(QPointF(90, 28)))
    drag_end = drag_start + QtCore.QPoint(110, 75)

    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=drag_start)
    QTest.mouseMove(view.viewport(), drag_end, delay=100)
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=drag_end)
    qapp.processEvents()

    moved = scene.graph.nodes[node.id]
    assert QPointF(moved.x, moved.y) != initial_position
    moved_position = QPointF(moved.x, moved.y)
    assert scene.undo()
    restored = scene.graph.nodes[node.id]
    assert QPointF(restored.x, restored.y) == initial_position
    assert scene.redo()
    redone = scene.graph.nodes[node.id]
    assert QPointF(redone.x, redone.y) == moved_position
    view.close()


def test_canvas_middle_mouse_pan_changes_viewport_scroll(qapp):
    scene = CanvasScene()
    view = CanvasView(scene)
    view.resize(900, 650)
    view.show()
    qapp.processEvents()

    horizontal_before = view.horizontalScrollBar().value()
    vertical_before = view.verticalScrollBar().value()
    start = view.viewport().rect().center()
    finish = start + QtCore.QPoint(70, 55)

    QTest.mousePress(view.viewport(), Qt.MouseButton.MiddleButton, pos=start)
    QTest.mouseMove(view.viewport(), finish, delay=100)
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.MiddleButton, pos=finish)
    qapp.processEvents()

    assert (
        view.horizontalScrollBar().value() != horizontal_before
        or view.verticalScrollBar().value() != vertical_before
    )
    view.close()


def test_connection_path_tracks_node_while_it_moves(qapp):
    scene = CanvasScene()
    source = scene.add_node(QPointF(0, 0))
    target = scene.add_node(QPointF(320, 0))
    scene.connect_pins((source.id, "out"), (target.id, "in"))

    edge = next(iter(scene.graph.connections.values()))
    connection_item = scene.connection_items[edge.id]
    target_item = scene.node_items[target.id]
    old_end = connection_item.path().currentPosition()

    target_item.setPos(520, 120)
    new_end = connection_item.path().currentPosition()

    assert new_end != old_end
    assert new_end == target_item.pin_position("in")


def test_canvas_rubber_band_selects_multiple_nodes(qapp):
    scene = CanvasScene()
    first = scene.add_node(QPointF(120, 120))
    second = scene.add_node(QPointF(360, 120))
    view = CanvasView(scene)
    view.resize(900, 650)
    view.show()
    qapp.processEvents()

    selection_start = view.mapFromScene(QPointF(70, 70))
    selection_end = view.mapFromScene(QPointF(590, 230))
    QTest.mousePress(view.viewport(), Qt.MouseButton.LeftButton, pos=selection_start)
    QTest.mouseMove(view.viewport(), selection_end, delay=100)
    QTest.mouseRelease(view.viewport(), Qt.MouseButton.LeftButton, pos=selection_end)
    qapp.processEvents()

    selected_ids = {item.node_id for item in scene.selectedItems() if hasattr(item, "node_id")}
    assert {first.id, second.id}.issubset(selected_ids)
    view.close()


def test_node_rename_is_undoable_and_redoable(qapp):
    scene = CanvasScene()
    node = scene.add_node(QPointF(120, 80), "Before")
    scene.rename_node(node.id, "After")
    assert scene.graph.nodes[node.id].name == "After"
    assert scene.undo()
    assert scene.graph.nodes[node.id].name == "Before"
    assert scene.redo()
    assert scene.graph.nodes[node.id].name == "After"


def test_minimap_click_changes_canvas_center(qapp):
    scene = CanvasScene()
    scene.add_node(QPointF(100, 100), "Left")
    scene.add_node(QPointF(1200, 900), "Right")
    view = CanvasView(scene)
    view.resize(1000, 700)
    view.show()
    qapp.processEvents()

    center = view.mapToScene(view.viewport().rect().center())
    QTest.mouseClick(
        view.minimap,
        Qt.MouseButton.LeftButton,
        pos=QPoint(155, 100),
    )
    qapp.processEvents()
    new_center = view.mapToScene(view.viewport().rect().center())
    assert new_center != center
    view.close()
