"""Interactive Qt canvas over the framework-independent graph model."""

import json
from uuid import uuid4

from PySide6.QtCore import QMimeData, QPoint, QPointF, QStringListModel, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QDrag, QPainter, QPainterPath, QPen, QPolygonF, QShortcut
from PySide6.QtWidgets import (
    QCompleter,
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsPathItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMenu,
    QWidget,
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


class ConnectionGraphicItem(QGraphicsPathItem):
    """Smooth typed connection with a directional arrow head."""

    def __init__(self, edge: Connection, color: str):
        super().__init__()
        self.edge_id = edge.id
        self.color = QColor(color)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setZValue(0)

    def paint(self, painter, option, widget=None):
        pen = QPen(self.color, 2.5 if self.isSelected() else 1.8)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(self.path())
        end = self.path().pointAtPercent(1.0)
        previous = self.path().pointAtPercent(0.97)
        dx = end.x() - previous.x()
        dy = end.y() - previous.y()
        length = max(1.0, (dx * dx + dy * dy) ** 0.5)
        ux, uy = dx / length, dy / length
        size = 10.0
        side = 4.5
        base = QPointF(end.x() - ux * size, end.y() - uy * size)
        left = QPointF(base.x() - uy * side, base.y() + ux * side)
        right = QPointF(base.x() + uy * side, base.y() - ux * side)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(self.color)
        painter.drawPolygon(QPolygonF([end, left, right]))


class NodeItem(QGraphicsRectItem):
    """Visual representation of one graph node and its pins."""

    def __init__(self, node: Node) -> None:
        height = max(82, 48 + max(len(node.inputs), len(node.outputs)) * 24)
        super().__init__(0, 0, 190, height)
        self.node_id = node.id
        self.setPos(node.x, node.y)
        self.data_type = node.metadata.get(
            "node_type", node.inputs[0].data_type if node.inputs else "any"
        )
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
        signature = node.metadata.get("signature")
        if signature:
            subtitle = QGraphicsTextItem(signature, self)
            subtitle.setDefaultTextColor(QColor("#a9b9cc"))
            subtitle.setTextWidth(164)
            subtitle.setPos(12, 27)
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
            "module": ("#274e62", "#55bce6"),
            "function": ("#354b72", "#88aef6"),
            "callable": ("#4d3b68", "#c3a0ff"),
        }
        header, accent = colors.get(self.data_type, colors["any"])
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(accent), 1.6 if self.isSelected() else 1.1))
        painter.setBrush(QBrush(QColor("#202b38")))
        painter.drawRoundedRect(self.rect(), 9, 9)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(header)))
        painter.drawRoundedRect(
            self.rect().adjusted(1, 1, -1, -max(1, self.rect().height() - 38)), 8, 8
        )
        if self.isSelected():
            painter.setPen(QPen(QColor("#e8f1ff"), 1, Qt.PenStyle.DashLine))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(self.rect().adjusted(3, 3, -3, -3), 7, 7)

    def pin_position(self, pin_id: str) -> QPointF:
        return self.mapToScene(self.pins[pin_id])

    def itemChange(self, change, value):
        result = super().itemChange(change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            current_scene = self.scene()
            if isinstance(current_scene, CanvasScene):
                current_scene.refresh_connections()
        return result


from shsb.desktop.blueprint_node import BlueprintNodeItem as NodeItem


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


class MiniMapOverlay(QWidget):
    """Clickable overview of all nodes and the current viewport."""

    def __init__(self, view):
        super().__init__(view.viewport())
        self.view = view
        self.setObjectName("canvas_minimap")
        self.setFixedSize(190, 132)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        self.setStyleSheet("background:#151c26;border:1px solid #52657c;border-radius:8px;")
        self.raise_()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor("#151c26"))
        scene = self.view.canvas_scene
        nodes = list(scene.node_items.values())
        if not nodes:
            painter.setPen(QColor("#728198"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Canvas overview")
            return
        bounds = scene.itemsBoundingRect().adjusted(-35, -35, 35, 35)
        if bounds.width() <= 0 or bounds.height() <= 0:
            return
        area = self.rect().adjusted(9, 9, -9, -9)
        sx = area.width() / bounds.width()
        sy = area.height() / bounds.height()
        scale = min(sx, sy)

        def point(x, y):
            return QPointF(
                area.left() + (x - bounds.left()) * scale,
                area.top() + (y - bounds.top()) * scale,
            )

        for item in nodes:
            rect = item.sceneBoundingRect()
            top_left = point(rect.left(), rect.top())
            width = max(3.0, rect.width() * scale)
            height = max(2.0, rect.height() * scale)
            colors = {"int": "#48b9e8", "float": "#b18af4", "str": "#55c6a4", "bool": "#e7ad52"}
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(colors.get(item.data_type, "#8aa6c8")))
            painter.drawRoundedRect(top_left.x(), top_left.y(), width, height, 2, 2)
        visible = self.view.mapToScene(self.view.viewport().rect()).boundingRect()
        top_left = point(visible.left(), visible.top())
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#ffffff"), 1))
        painter.drawRect(
            top_left.x(),
            top_left.y(),
            visible.width() * scale,
            visible.height() * scale,
        )

    def mousePressEvent(self, event):
        scene = self.view.canvas_scene
        bounds = scene.itemsBoundingRect().adjusted(-35, -35, 35, 35)
        if bounds.width() > 0 and bounds.height() > 0:
            area = self.rect().adjusted(9, 9, -9, -9)
            scale = min(area.width() / bounds.width(), area.height() / bounds.height())
            x = bounds.left() + (event.position().x() - area.left()) / scale
            y = bounds.top() + (event.position().y() - area.top()) / scale
            self.view.centerOn(x, y)
            self.update()
        super().mousePressEvent(event)


class NodeSearchOverlay(QLineEdit):
    """Fast node finder shown directly on the canvas."""

    def __init__(self, view):
        super().__init__(view.viewport())
        self.view = view
        self.setObjectName("node_search")
        self.setPlaceholderText("Search nodes…  (Ctrl+K)")
        self.setClearButtonEnabled(True)
        self.setFixedWidth(260)
        self.setStyleSheet(
            "QLineEdit{background:#202b38;border:1px solid #536579;border-radius:7px;"
            "padding:7px 10px;color:#eaf0f7;}"
            "QLineEdit:focus{border-color:#58b9df;}"
        )
        self.completer = QCompleter(self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self.setCompleter(self.completer)
        self.returnPressed.connect(self.locate_current)
        self.textChanged.connect(self.refresh_candidates)
        self.hide()

    def refresh_candidates(self, text):
        names = [
            item.node_id + "  " + self.view.canvas_scene.graph.nodes[item.node_id].name
            for item in self.view.canvas_scene.node_items.values()
        ]
        self.completer.setModel(QStringListModel(names, self.completer))
        if text:
            self.completer.setCompletionPrefix(text)
            self.completer.complete()

    def locate_current(self):
        query = self.text().strip().casefold()
        if not query:
            return
        for node_id, item in self.view.canvas_scene.node_items.items():
            name = self.view.canvas_scene.graph.nodes[node_id].name
            if query in name.casefold() or query in node_id.casefold():
                self.view.centerOn(item)
                item.setSelected(True)
                self.view.setFocus()
                self.hide()
                return
        self.setToolTip("No matching node found")


class CanvasScene(QGraphicsScene):
    """Qt scene that delegates graph invariants and history to the domain layer."""

    graphChanged = Signal()

    def __init__(
        self,
        graph: Graph | None = None,
        parent=None,
        command_stack: CommandStack | None = None,
    ) -> None:
        super().__init__(parent)
        self.graph = graph or Graph()
        self.commands = command_stack or CommandStack(self.graph)
        self.node_items: dict[str, NodeItem] = {}
        self.connection_items: dict[str, ConnectionGraphicItem] = {}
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
        source = self.graph.nodes[edge.source_node_id]
        pin = source.pin(edge.source_pin_id)
        colors = {
            "int": "#48b9e8",
            "float": "#b18af4",
            "str": "#55c6a4",
            "bool": "#e7ad52",
            "any": "#8aa6c8",
            "exec": "#e5edf7",
        }
        item = ConnectionGraphicItem(edge, colors.get(pin.data_type, "#8aa6c8"))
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
        node.inputs.insert(0, Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"))
        node.outputs.insert(0, Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"))
        self.commands.execute(lambda graph: graph.add_node(node))
        self.rebuild()
        self.graphChanged.emit()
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
        self.graphChanged.emit()

    def undo(self) -> bool:
        changed = self.commands.undo()
        if changed:
            self.pending_pin = None
            self.rebuild()
            self.graphChanged.emit()
        return changed

    def redo(self) -> bool:
        changed = self.commands.redo()
        if changed:
            self.pending_pin = None
            self.rebuild()
            self.graphChanged.emit()
        return changed

    def rename_node(self, node_id: str, name: str) -> None:
        """Rename a node as an undoable graph command."""
        normalized = name.strip()
        if not normalized:
            raise GraphValidationError("Node name cannot be empty")
        if node_id not in self.graph.nodes:
            raise GraphValidationError(f"Unknown node: {node_id}")
        if self.graph.nodes[node_id].name == normalized:
            return
        self.commands.execute(lambda graph: setattr(graph.nodes[node_id], "name", normalized))
        self.rebuild()
        self.graphChanged.emit()

    def delete_selected(self) -> int:
        node_ids = [item.node_id for item in self.selectedItems() if isinstance(item, NodeItem)]
        if not node_ids:
            return 0

        def remove_nodes(graph: Graph) -> None:
            for node_id in node_ids:
                graph.remove_node(node_id)

        self.commands.execute(remove_nodes)
        self.rebuild()
        self.graphChanged.emit()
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
        self.graphChanged.emit()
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
        self.graphChanged.emit()


class CanvasView(QGraphicsView):
    """Canvas viewport with node creation, linking, selection, zoom and pan."""

    applyBlueprintRequested = Signal()

    def __init__(self, scene: CanvasScene | None = None, parent=None, session=None) -> None:
        self.document_session = session
        self.canvas_scene = scene or CanvasScene(
            session.graph if session is not None else None,
            command_stack=session.commands if session is not None else None,
        )
        if session is not None:
            self.canvas_scene.commands = session.commands
        super().__init__(self.canvas_scene, parent)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setDragMode(QGraphicsView.DragMode.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setAcceptDrops(True)
        self.viewport().setAcceptDrops(True)
        self._before: dict[str, QPointF] = {}
        self._pan: QPoint | None = None
        self.search_overlay = NodeSearchOverlay(self)
        self.minimap = MiniMapOverlay(self)
        shortcut = QShortcut("Ctrl+K", self)
        shortcut.activated.connect(self.show_node_search)
        apply_shortcut = QShortcut("Ctrl+Shift+S", self)
        apply_shortcut.activated.connect(self.applyBlueprintRequested.emit)
        self.canvas_scene.graphChanged.connect(self.minimap.update)

    def show_node_search(self):
        self.search_overlay.refresh_candidates("")
        self.search_overlay.show()
        self.search_overlay.move(12, 12)
        self.search_overlay.setFocus()
        self.search_overlay.selectAll()

    def focus_all(self):
        bounds = self.canvas_scene.itemsBoundingRect()
        if not bounds.isNull():
            self.fitInView(bounds.adjusted(-60, -60, 60, 60), Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.search_overlay.move(12, 12)
        self.minimap.move(
            self.viewport().width() - self.minimap.width() - 12,
            self.viewport().height() - self.minimap.height() - 12,
        )

    def build_context_menu(self, item=None, scene_position=None):
        if item is not None:
            parent_item = item if isinstance(item, NodeItem) else item.parentItem()
            if isinstance(parent_item, NodeItem):
                parent_item.setSelected(True)
        menu = QMenu(self)
        add_action = menu.addAction("Add Node")
        add_action.triggered.connect(
            lambda: self.canvas_scene.add_node(
                scene_position
                if scene_position is not None
                else self.mapToScene(self.viewport().rect().center())
            )
        )
        delete_action = menu.addAction("Delete Selected")
        delete_action.triggered.connect(self.canvas_scene.delete_selected)
        menu.addSeparator()
        group_action = menu.addAction("Group Selected")
        group_action.triggered.connect(self.canvas_scene.group_selected)
        frame_action = menu.addAction("Frame All Nodes")
        frame_action.triggered.connect(self.focus_all)
        apply_action = menu.addAction("Apply Blueprint to Code")
        apply_action.setEnabled(self.document_session is not None)
        apply_action.triggered.connect(self.applyBlueprintRequested.emit)
        return menu

    def contextMenuEvent(self, event):
        item = self.itemAt(event.pos())
        menu = self.build_context_menu(item, self.mapToScene(event.pos()))
        menu.exec(event.globalPos())

    @staticmethod
    def _decode_project_item(mime_data):
        if not mime_data.hasFormat("application/x-shsb-project-symbol+json"):
            return None
        try:
            payload = json.loads(
                bytes(mime_data.data("application/x-shsb-project-symbol+json")).decode("utf-8")
            )
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        if not isinstance(payload, dict) or payload.get("kind") not in {
            "python_file",
            "file",
            "function",
            "class",
        }:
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
        if self.document_session is not None:
            kind = payload["kind"]
            if kind == "function":
                self.document_session.add_function_reference(
                    path, payload["name"], position.x(), position.y()
                )
            else:
                self.document_session.add_file_reference(path, position.x(), position.y())
            self.canvas_scene.rebuild()
            self.canvas_scene.graphChanged.emit()
            self._show_status("Added importable project reference: " + path.name)
            return
        kind = payload["kind"]
        if kind == "function":
            symbol = payload.get("name", "function")
            node = Node.create(symbol + "  •  " + path.name, position.x(), position.y(), "callable")
            args = payload.get("args", [])
            node.inputs = [
                Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"),
                *[Pin("arg_" + str(i), name, PinDirection.INPUT, "any") for i, name in enumerate(args)],
            ]
            node.outputs = [
                Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"),
                Pin("return", "Return", PinDirection.OUTPUT, "any"),
            ]
        else:
            node = Node.create(path.name, position.x(), position.y(), "module")
            node.inputs.insert(0, Pin("exec_in", "Exec In", PinDirection.INPUT, "exec"))
            node.outputs.insert(0, Pin("exec_out", "Exec Out", PinDirection.OUTPUT, "exec"))
        node.metadata = {"kind": "unbound_reference", "source_path": str(path)}
        self.canvas_scene.commands.execute(lambda graph: graph.add_node(node))
        self.canvas_scene.rebuild()
        self.canvas_scene.graphChanged.emit()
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
        if (
            self._decode_node_template(event.mimeData()) is not None
            or self._decode_project_item(event.mimeData()) is not None
        ):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dragMoveEvent(self, event) -> None:
        if (
            self._decode_node_template(event.mimeData()) is not None
            or self._decode_project_item(event.mimeData()) is not None
        ):
            event.setDropAction(Qt.DropAction.CopyAction)
            event.accept()
        else:
            event.ignore()

    def dropEvent(self, event) -> None:
        scene_position = self.mapToScene(event.position().toPoint())
        template = self._decode_node_template(event.mimeData())
        project_item = self._decode_project_item(event.mimeData())
        if template is not None:
            self.canvas_scene.add_node(
                scene_position, name=template["name"], data_type=template["data_type"]
            )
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
