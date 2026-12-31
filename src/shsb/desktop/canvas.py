"""Interactive Qt canvas over the framework-independent graph model."""

import json
from uuid import uuid4

from PySide6.QtCore import QMimeData, QPoint, QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QDrag, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsPathItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QListWidget,
    QListWidgetItem,
)

from shsb.core.graph import (
    CommandStack,
    Connection,
    Graph,
    GraphValidationError,
    Node,
    NodeGroup,
    Pin,
    PinDirection,
)

NODE_TEMPLATE_MIME = "application/x-shsb-node-template+json"
SUPPORTED_NODE_TYPES = {"any", "bool", "int", "float", "str"}


class NodeItem(QGraphicsRectItem):
    """Visual representation of one graph node and its pins."""

    def __init__(self, node: Node) -> None:
        height = max(82, 48 + max(len(node.inputs), len(node.outputs)) * 24)
        super().__init__(0, 0, 190, height)
        self.node_id = node.id
        self.setPos(node.x, node.y)
        self.data_type = node.inputs[0].data_type if node.inputs else "any"
        self.setBrush(QBrush(QColor("#202b38")))
        self.setPen(QPen(QColor("#536579"), 1.5))
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemIsSelectable)
        self.setFlag(QGraphicsRectItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setZValue(1)
        title = QGraphicsTextItem(node.name, self)
        title.setDefaultTextColor(QColor("#f7f9fc"))
        title.setPos(12, 7)
        title.setTextWidth(164)
        self.setToolTip("Type: " + self.data_type + "\\nNode ID: " + node.id)
        self.pins: dict[str, QPointF] = {}
        for pins, x, is_input in ((node.inputs, 0, True), (node.outputs, 190, False)):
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

    def paint(self, painter, option, widget=None):
        colors = {
            "any": ("#34445a", "#8aa6c8"),
            "int": ("#173e58", "#48b9e8"),
            "float": ("#44345e", "#b18af4"),
            "str": ("#17483f", "#55c6a4"),
            "bool": ("#59401e", "#e7ad52"),
        }
        header, accent = colors.get(self.data_type, colors["any"])
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(accent), 1.6 if self.isSelected() else 1.1))
        painter.setBrush(QBrush(QColor("#202b38")))
        painter.drawRoundedRect(self.rect(), 9, 9)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(header)))
        painter.drawRoundedRect( self.rect().adjusted(1, 1, -1, -max(1, self.rect().height()-38)), 8, 8)
        if self.isSelected():
            painter.setPen(QPen(QColor("#e8f1ff"), 1, Qt.PenStyle.DashLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(self.rect().adjusted(3,3,-3,-3),7,7)

    def pin_position(self, pin_id: str) -> QPointF:
        return self.mapToScene(self.pins[pin_id])

    def itemChange(self, change, value):
        result = super().itemChange(change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            current_scene = self.scene()
            if isinstance(current_scene, CanvasScene):
                current_scene.refresh_connections()
        return result


class NodePalette(QListWidget):
    """Draggable palette of initial, typed node templates."""

    TEMPLATES = (
        {"label": "Generic Node", "name": "Node", "data_type": "any"},
        {"label": "Integer Node", "name": "Integer", "data_type": "int"},
        {"label": "Float Node", "name": "Float", "data_type": "float"},
        {"label": "Text Node", "name": "Text", "data_type": "str"},
        {"label": "Boolean Node", "name": "Boolean", "data_type": "bool"},
    )

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("node_palette")
        self.setDragEnabled(True)
        self.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        for template in self.TEMPLATES:
            item = QListWidgetItem(template["label"])
            item.setData(Qt.ItemDataRole.UserRole, template)
            item.setToolTip("Drag this node onto the canvas.")
            self.addItem(item)

    @staticmethod
    def create_mime_data(template: dict) -> QMimeData:
        mime_data = QMimeData()
        payload = {
            "schema_version": 1,
            "name": template.get("name"),
            "data_type": template.get("data_type"),
        }
        mime_data.setData(NODE_TEMPLATE_MIME, json.dumps(payload).encode("utf-8"))
        return mime_data

    def startDrag(self, supported_actions) -> None:
        item = self.currentItem()
        if item is None:
            return
        drag = QDrag(self)
        drag.setMimeData(self.create_mime_data(item.data(Qt.ItemDataRole.UserRole)))
        drag.exec(Qt.DropAction.CopyAction)


class CanvasScene(QGraphicsScene):
    """Qt scene that delegates graph invariants and history to the domain layer."""

    def __init__(self, graph: Graph | None = None, parent=None) -> None:
        super().__init__(parent)
        self.graph = graph or Graph()
        self.commands = CommandStack(self.graph)
        self.node_items: dict[str, NodeItem] = {}
        self.connection_items: dict[str, QGraphicsPathItem] = {}
        self.pending_pin: tuple[str, str] | None = None
        self.setSceneRect(-3000, -3000, 6000, 6000)
        self.rebuild()

    def rebuild(self) -> None:
        self.clear()
        self.node_items.clear()
        self.connection_items.clear()
        for node in self.graph.nodes.values():
            item = NodeItem(node)
            self.addItem(item)
            self.node_items[node.id] = item
        for edge in self.graph.connections.values():
            self._draw_connection(edge)

    def _connection_path(self, edge: Connection) -> QPainterPath:
        start = self.node_items[edge.source_node_id].pin_position(edge.source_pin_id)
        end = self.node_items[edge.target_node_id].pin_position(edge.target_pin_id)
        path = QPainterPath(start)
        bend = max(45.0, abs(end.x() - start.x()) / 2)
        path.cubicTo(start.x() + bend, start.y(), end.x() - bend, end.y(), end.x(), end.y())
        return path

    def _draw_connection(self, edge: Connection) -> None:
        item = QGraphicsPathItem()
        item.setPen(QPen(QColor("#70a8e8"), 2))
        item.setZValue(0)
        self.addItem(item)
        self.connection_items[edge.id] = item
        item.setPath(self._connection_path(edge))

    def refresh_connections(self) -> None:
        """Update paths live while nodes move, without rebuilding the entire scene."""
        active_ids = set(self.graph.connections)
        for connection_id in tuple(self.connection_items):
            if connection_id not in active_ids:
                self.removeItem(self.connection_items.pop(connection_id))
        for edge in self.graph.connections.values():
            item = self.connection_items.get(edge.id)
            if item is None:
                self._draw_connection(edge)
            else:
                item.setPath(self._connection_path(edge))

    def add_node(
        self, position: QPointF | None = None, name: str = "Node", data_type: str = "any"
    ) -> Node:
        if data_type not in SUPPORTED_NODE_TYPES:
            raise GraphValidationError(f"Unsupported node data type: {data_type}")
        point = position or QPointF(0, 0)
        node = Node.create(name, point.x(), point.y(), data_type)
        self.commands.execute(lambda graph: graph.add_node(node))
        self.rebuild()
        return node

    def connect_pins(self, first: tuple[str, str], second: tuple[str, str]) -> None:
        first_pin = self.graph.nodes[first[0]].pin(first[1])
        second_pin = self.graph.nodes[second[0]].pin(second[1])
        if first_pin.direction.value == "input" and second_pin.direction.value == "output":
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
        node_ids = [item.node_id for item in self.selectedItems() if isinstance(item, NodeItem)]
        if not node_ids:
            return 0

        def remove_nodes(graph: Graph) -> None:
            for node_id in node_ids:
                graph.remove_node(node_id)

        self.commands.execute(remove_nodes)
        self.rebuild()
        return len(node_ids)

    def group_selected(self) -> bool:
        node_ids = [item.node_id for item in self.selectedItems() if isinstance(item, NodeItem)]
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
    """Canvas viewport with node creation, linking, selection, zoom and pan."""

    def __init__(self, scene: CanvasScene | None = None, parent=None) -> None:
        self.canvas_scene = scene or CanvasScene()
        super().__init__(self.canvas_scene, parent)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self._before: dict[str, QPointF] = {}
        self._pan: QPoint | None = None

    @staticmethod
    def _decode_project_item(mime_data):
        if not mime_data.hasFormat("application/x-shsb-project-symbol+json"):
            return None
        try:
            payload = json.loads(bytes(mime_data.data("application/x-shsb-project-symbol+json")).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        if not isinstance(payload, dict) or payload.get("kind") not in {"python_file", "file", "function", "class"}:
            return None
        path = payload.get("path")
        if not isinstance(path, str) or not path:
            return None
        if payload.get("kind") == "function":
            args = payload.get("args", [])
            if not isinstance(args, list) or any(not isinstance(arg, str) for arg in args):
                return None
        return payload

    def _add_project_reference(self, payload, position):
        from pathlib import Path
        path = Path(payload["path"])
        kind = payload["kind"]
        if kind == "function":
            symbol = payload.get("name", "function")
            node = Node.create(symbol + "  •  " + path.name, position.x(), position.y(), "any")
            args = payload.get("args", [])
            node.inputs = [Pin("arg_" + str(i), name, PinDirection.INPUT, "any") for i, name in enumerate(args)]
            node.outputs = [Pin("return", "Return", PinDirection.OUTPUT, "any")]
        else:
            label = path.name if kind != "class" else payload.get("name", path.stem)
            node = Node.create(label, position.x(), position.y(), "any")
            node.inputs = [Pin("context", "Context", PinDirection.INPUT, "any")]
            node.outputs = [Pin("reference", "Reference", PinDirection.OUTPUT, "any")]
        self.canvas_scene.commands.execute(lambda graph: graph.add_node(node))
        self.canvas_scene.rebuild()
        self._show_status("Added " + kind + " reference: " + path.name)

    @staticmethod
    def _decode_node_template(mime_data) -> dict | None:
        if not mime_data.hasFormat(NODE_TEMPLATE_MIME):
            return None
        try:
            payload = json.loads(bytes(mime_data.data(NODE_TEMPLATE_MIME)).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        if not isinstance(payload, dict) or payload.get("schema_version") != 1:
            return None
        name, data_type = payload.get("name"), payload.get("data_type")
        if (
            not isinstance(name, str)
            or not name.strip()
            or len(name) > 80
            or not isinstance(data_type, str)
            or data_type not in SUPPORTED_NODE_TYPES
        ):
            return None
        return {"name": name.strip(), "data_type": data_type}

    def dragEnterEvent(self, event) -> None:
        if self._decode_node_template(event.mimeData()) is not None or self._decode_project_item(event.mimeData()) is not None:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        if self._decode_node_template(event.mimeData()) is not None or self._decode_project_item(event.mimeData()) is not None:
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        scene_position = self.mapToScene(event.position().toPoint())
        template = self._decode_node_template(event.mimeData())
        project_item = self._decode_project_item(event.mimeData())
        if template is not None:
            self.canvas_scene.add_node(scene_position, name=template["name"], data_type=template["data_type"])
        elif project_item is not None:
            self._add_project_reference(project_item, scene_position)
        else:
            event.ignore()
            return
        event.setDropAction(Qt.DropAction.CopyAction)
        event.accept()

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
                        self.canvas_scene.connect_pins(self.canvas_scene.pending_pin, pin_data)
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
