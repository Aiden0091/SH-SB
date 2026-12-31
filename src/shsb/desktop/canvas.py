"""Interactive Qt canvas over the framework-independent graph model."""

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QGraphicsEllipseItem, QGraphicsPathItem, QGraphicsRectItem, QGraphicsScene, QGraphicsTextItem, QGraphicsView

from shsb.core.graph import Connection, Graph, GraphValidationError, GraphStore, Node


class NodeItem(QGraphicsRectItem):
    def __init__(self, node: Node) -> None:
        super().__init__(0, 0, 180, 82)
        self.node_id = node.id
        self.setPos(node.x, node.y)
        self.setBrush(QBrush(QColor("#303b4a")))
        self.setPen(QPen(QColor("#8293a8"), 1.5))
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable)
        title = QGraphicsTextItem(node.name, self)
        title.setDefaultTextColor(QColor("#f4f7fb"))
        title.setPos(12, 7)
        self.pins = {}
        for pin, x, color in ((node.inputs[0], 0, "#65c7a5"), (node.outputs[0], 180, "#e6b566")):
            marker = QGraphicsEllipseItem(-5, -5, 10, 10, self)
            marker.setPos(x, 48)
            marker.setBrush(QBrush(QColor(color)))
            marker.setData(0, (node.id, pin.id))
            self.pins[pin.id] = QPointF(x, 48)

    def pin_position(self, pin_id: str) -> QPointF:
        return self.mapToScene(self.pins[pin_id])


class CanvasScene(QGraphicsScene):
    def __init__(self, graph: Graph | None = None, parent=None) -> None:
        super().__init__(parent)
        self.graph = graph or Graph()
        self.history = []
        self.redo_history = []
        self.pending_pin = None
        self.setSceneRect(-3000, -3000, 6000, 6000)
        self.rebuild()

    def _snapshot(self) -> None:
        self.history.append(self.graph.to_dict())
        self.history = self.history[-200:]
        self.redo_history.clear()

    def rebuild(self) -> None:
        self.clear()
        self.node_items = {}
        self.connection_items = []
        for node in self.graph.nodes.values():
            item = NodeItem(node)
            self.addItem(item)
            self.node_items[node.id] = item
        for edge in self.graph.connections.values():
            self._draw_connection(edge)

    def _draw_connection(self, edge: Connection) -> None:
        start = self.node_items[edge.source_node_id].pin_position(edge.source_pin_id)
        end = self.node_items[edge.target_node_id].pin_position(edge.target_pin_id)
        path = QPainterPath(start)
        path.cubicTo(start.x() + 55, start.y(), end.x() - 55, end.y(), end.x(), end.y())
        item = QGraphicsPathItem(path)
        item.setPen(QPen(QColor("#70a8e8"), 2))
        item.setZValue(-1)
        self.addItem(item)
        self.connection_items.append(item)

    def add_node(self, position: QPointF = QPointF(0, 0)) -> Node:
        node = Node.create("Node", position.x(), position.y())
        self._snapshot()
        self.graph.add_node(node)
        self.rebuild()
        return node

    def connect_pins(self, first: tuple[str, str], second: tuple[str, str]) -> None:
        a, b = self.graph.nodes[first[0]].pin(first[1]), self.graph.nodes[second[0]].pin(second[1])
        if a.direction.value == "input" and b.direction.value == "output":
            first, second = second, first
        edge = Connection.create(first, second)
        self._snapshot()
        self.graph.add_connection(edge)
        self.pending_pin = None
        self.rebuild()

    def undo(self) -> bool:
        if not self.history:
            return False
        self.redo_history.append(self.graph.to_dict())
        self.graph = Graph.from_dict(self.history.pop())
        self.rebuild()
        return True

    def redo(self) -> bool:
        if not self.redo_history:
            return False
        self.history.append(self.graph.to_dict())
        self.graph = Graph.from_dict(self.redo_history.pop())
        self.rebuild()
        return True

    def delete_selected(self) -> None:
        ids = [item.node_id for item in self.selectedItems() if isinstance(item, NodeItem)]
        if not ids:
            return
        self._snapshot()
        for node_id in ids:
            self.graph.remove_node(node_id)
        self.rebuild()

    def group_selected(self) -> bool:
        ids = [item.node_id for item in self.selectedItems() if isinstance(item, NodeItem)]
        if len(ids) < 2:
            return False
        from uuid import uuid4
        from shsb.core.graph import NodeGroup

        self._snapshot()
        group = NodeGroup(uuid4().hex, "Group", ids)
        self.graph.add_group(group)
        self.rebuild()
        return True

    def commit_positions(self, before: dict[str, QPointF]) -> None:
        changed = False
        for node_id, old in before.items():
            item = self.node_items.get(node_id)
            if item is not None and item.pos() != old:
                self.graph.nodes[node_id].x = item.x()
                self.graph.nodes[node_id].y = item.y()
                changed = True
        if changed:
            self._snapshot()
            self.rebuild()


class CanvasView(QGraphicsView):
    def __init__(self, scene: CanvasScene | None = None, parent=None) -> None:
        self.canvas_scene = scene or CanvasScene()
        super().__init__(self.canvas_scene, parent)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self._before = {}
        self._pan = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return
        if event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.position().toPoint())
            data = item.data(0) if item is not None else None
            if isinstance(data, tuple) and len(data) == 2:
                if self.canvas_scene.pending_pin is None:
                    self.canvas_scene.pending_pin = data
                else:
                    try:
                        self.canvas_scene.connect_pins(self.canvas_scene.pending_pin, data)
                    except GraphValidationError as error:
                        self.canvas_scene.pending_pin = None
                        self.window().statusBar().showMessage(str(error), 4000)
                event.accept()
                return
            self._before = {item.node_id: item.pos() for item in self.canvas_scene.selectedItems()
                            if isinstance(item, NodeItem)}
            if isinstance(item, NodeItem):
                self._before.setdefault(item.node_id, item.pos())
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._pan is not None:
            point = event.position().toPoint()
            delta = point - self._pan
            self._pan = point
            self.horizontalScrollBar().setValue(self.horizontalScrollBar().value() - delta.x())
            self.verticalScrollBar().setValue(self.verticalScrollBar().value() - delta.y())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan = None
            self.unsetCursor()
            event.accept()
            return
        super().mouseReleaseEvent(event)
        if self._before:
            self.canvas_scene.commit_positions(self._before)
            self._before.clear()

    def wheelEvent(self, event) -> None:
        self.scale(1.15 if event.angleDelta().y() > 0 else 1 / 1.15,
                   1.15 if event.angleDelta().y() > 0 else 1 / 1.15)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Delete:
            self.canvas_scene.delete_selected()
            event.accept()
        elif event.key() == Qt.Key.Key_Z and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.canvas_scene.undo()
            event.accept()
        elif event.key() == Qt.Key.Key_Y and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.canvas_scene.redo()
            event.accept()
        else:
            super().keyPressEvent(event)
