"""Interactive Qt canvas over the framework-independent graph model."""

from uuid import uuid4

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsPathItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
)

from shsb.core.graph import (
    CommandStack,
    Connection,
    Graph,
    GraphValidationError,
    Node,
    NodeGroup,
)


class NodeItem(QGraphicsRectItem):
    """Visual representation of one graph node and its pins."""

    def __init__(self, node: Node) -> None:
        height = max(82, 48 + max(len(node.inputs), len(node.outputs)) * 24)
        super().__init__(0, 0, 190, height)
        self.node_id = node.id
        self.setPos(node.x, node.y)
        self.setBrush(QBrush(QColor("#303b4a")))
        self.setPen(QPen(QColor("#8293a8"), 1.5))
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable)

        title = QGraphicsTextItem(node.name, self)
        title.setDefaultTextColor(QColor("#f4f7fb"))
        title.setPos(12, 7)

        self.pins: dict[str, QPointF] = {}
        for pins, x, is_input in (
            (node.inputs, 0, True),
            (node.outputs, 190, False),
        ):
            for index, pin in enumerate(pins):
                y = 48 + index * 24
                marker = QGraphicsEllipseItem(-5, -5, 10, 10, self)
                marker.setPos(x, y)
                marker.setBrush(QBrush(QColor("#65c7a5" if is_input else "#e6b566")))
                marker.setPen(QPen(QColor("#18202a"), 1))
                marker.setData(0, (node.id, pin.id))

                label = QGraphicsTextItem(pin.name, self)
                label.setDefaultTextColor(QColor("#dce4ed"))
                label.setPos(10 if is_input else 105, y - 12)
                self.pins[pin.id] = QPointF(x, y)

    def pin_position(self, pin_id: str) -> QPointF:
        """Return a pin's position in scene coordinates."""
        return self.mapToScene(self.pins[pin_id])


class CanvasScene(QGraphicsScene):
    """Qt scene that delegates graph invariants and history to the domain layer."""

    def __init__(self, graph: Graph | None = None, parent=None) -> None:
        super().__init__(parent)
        self.graph = graph or Graph()
        self.commands = CommandStack(self.graph)
        self.node_items: dict[str, NodeItem] = {}
        self.connection_items: list[QGraphicsPathItem] = []
        self.pending_pin: tuple[str, str] | None = None
        self.setSceneRect(-3000, -3000, 6000, 6000)
        self.rebuild()

    def rebuild(self) -> None:
        """Recreate graphics items from the current domain graph."""
        self.clear()
        self.node_items.clear()
        self.connection_items.clear()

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
        bend = max(45.0, abs(end.x() - start.x()) / 2)
        path.cubicTo(
            start.x() + bend,
            start.y(),
            end.x() - bend,
            end.y(),
            end.x(),
            end.y(),
        )
        item = QGraphicsPathItem(path)
        item.setPen(QPen(QColor("#70a8e8"), 2))
        item.setZValue(-1)
        self.addItem(item)
        self.connection_items.append(item)

    def add_node(self, position: QPointF | None = None) -> Node:
        """Add a node and make the operation undoable."""
        point = position or QPointF(0, 0)
        node = Node.create("Node", point.x(), point.y())
        self.commands.execute(lambda graph: graph.add_node(node))
        self.rebuild()
        return node

    def connect_pins(
        self,
        first: tuple[str, str],
        second: tuple[str, str],
    ) -> None:
        """Create a validated edge, accepting either click order."""
        first_pin = self.graph.nodes[first[0]].pin(first[1])
        second_pin = self.graph.nodes[second[0]].pin(second[1])
        if (
            first_pin.direction.value == "input"
            and second_pin.direction.value == "output"
        ):
            first, second = second, first

        edge = Connection.create(first, second)
        self.commands.execute(lambda graph: graph.add_connection(edge))
        self.pending_pin = None
        self.rebuild()

    def undo(self) -> bool:
        changed = self.commands.undo()
        if changed:
            self.pending_pin = None
            self.rebuild()
        return changed

    def redo(self) -> bool:
        changed = self.commands.redo()
        if changed:
            self.pending_pin = None
            self.rebuild()
        return changed

    def delete_selected(self) -> int:
        node_ids = [
            item.node_id
            for item in self.selectedItems()
            if isinstance(item, NodeItem)
        ]
        if not node_ids:
            return 0

        def remove_nodes(graph: Graph) -> None:
            for node_id in node_ids:
                graph.remove_node(node_id)

        self.commands.execute(remove_nodes)
        self.rebuild()
        return len(node_ids)

    def group_selected(self) -> bool:
        node_ids = [
            item.node_id
            for item in self.selectedItems()
            if isinstance(item, NodeItem)
        ]
        if len(node_ids) < 2:
            return False

        group = NodeGroup(uuid4().hex, "Group", node_ids)
        try:
            self.commands.execute(lambda graph: graph.add_group(group))
        except GraphValidationError:
            return False
        self.rebuild()
        return True

    def commit_positions(self, before: dict[str, QPointF]) -> None:
        """Record node movement after the graphics view completes a drag."""
        updates = {
            node_id: item.pos()
            for node_id, original_position in before.items()
            if (item := self.node_items.get(node_id)) is not None
            and item.pos() != original_position
        }
        if not updates:
            return

        def apply_positions(graph: Graph) -> None:
            for node_id, position in updates.items():
                graph.nodes[node_id].x = position.x()
                graph.nodes[node_id].y = position.y()

        self.commands.execute(apply_positions)
        self.rebuild()


class CanvasView(QGraphicsView):
    """Canvas viewport with node selection, pin linking, zoom and pan."""

    def __init__(self, scene: CanvasScene | None = None, parent=None) -> None:
        self.canvas_scene = scene or CanvasScene()
        super().__init__(self.canvas_scene, parent)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self._before: dict[str, QPointF] = {}
        self._pan: QPoint | None = None

    def _show_status(self, message: str, timeout: int = 2500) -> None:
        window = self.window()
        if hasattr(window, "statusBar"):
            window.statusBar().showMessage(message, timeout)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.MiddleButton:
            self._pan = event.position().toPoint()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            event.accept()
            return

        if event.button() == Qt.MouseButton.LeftButton:
            item = self.itemAt(event.position().toPoint())
            pin_data = item.data(0) if item is not None else None
            if isinstance(pin_data, tuple) and len(pin_data) == 2:
                if self.canvas_scene.pending_pin is None:
                    self.canvas_scene.pending_pin = pin_data
                    self._show_status("Select a second pin to connect.")
                else:
                    try:
                        self.canvas_scene.connect_pins(
                            self.canvas_scene.pending_pin,
                            pin_data,
                        )
                        self._show_status("Connection created.")
                    except (GraphValidationError, KeyError) as error:
                        self.canvas_scene.pending_pin = None
                        self._show_status(str(error), 4000)
                event.accept()
                return

            self._before = {
                selected.node_id: selected.pos()
                for selected in self.canvas_scene.selectedItems()
                if isinstance(selected, NodeItem)
            }
            if isinstance(item, NodeItem):
                self._before.setdefault(item.node_id, item.pos())

        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._pan is not None:
            point = event.position().toPoint()
            delta = point - self._pan
            self._pan = point
            self.horizontalScrollBar().setValue(
                self.horizontalScrollBar().value() - delta.x()
            )
            self.verticalScrollBar().setValue(
                self.verticalScrollBar().value() - delta.y()
            )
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
        delta = event.angleDelta().y()
        if delta == 0:
            event.ignore()
            return
        factor = 1.15 if delta > 0 else 1 / 1.15
        self.scale(factor, factor)

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Delete:
            self.canvas_scene.delete_selected()
            event.accept()
            return

        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            if event.key() == Qt.Key.Key_Z:
                self.canvas_scene.undo()
                event.accept()
                return
            if event.key() == Qt.Key.Key_Y:
                self.canvas_scene.redo()
                event.accept()
                return

        super().keyPressEvent(event)
