"""Polished, typed Blueprint node cards for the SH-SB canvas."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetrics, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsRectItem,
    QGraphicsTextItem,
)

from shsb.core.graph import Node

NODE_WIDTH = 260.0
HEADER_HEIGHT = 58.0
EXEC_LANE_HEIGHT = 34.0
DATA_ROW_HEIGHT = 30.0
LABEL_WIDTH = 104.0


class BlueprintNodeItem(QGraphicsRectItem):
    """A named node card with a header, execution lane and typed data rows."""

    TYPE_COLORS = {
        "any": ("#35475d", "#9eafc3"),
        "bool": ("#584522", "#e6b85f"),
        "int": ("#174a69", "#58c4ee"),
        "float": ("#49396b", "#bea5fa"),
        "str": ("#175447", "#65d6b4"),
        "module": ("#24506a", "#69c5e9"),
        "function": ("#344e7b", "#9bbaff"),
        "function_definition": ("#344e7b", "#9bbaff"),
        "callable": ("#563b78", "#d0adff"),
        "asset": ("#465361", "#b4c1ce"),
    }
    PIN_COLORS = {
        "any": "#aabbd0",
        "bool": "#e6b85f",
        "int": "#58c4ee",
        "float": "#bea5fa",
        "str": "#65d6b4",
        "exec": "#eef3fa",
    }

    def __init__(self, node: Node) -> None:
        self.node_id = node.id
        self.data_type = str(
            node.metadata.get(
                "node_type",
                next((pin.data_type for pin in node.inputs if pin.data_type != "exec"), "any"),
            )
        )
        self.exec_inputs = [pin for pin in node.inputs if pin.data_type == "exec"]
        self.exec_outputs = [pin for pin in node.outputs if pin.data_type == "exec"]
        self.data_inputs = [pin for pin in node.inputs if pin.data_type != "exec"]
        self.data_outputs = [pin for pin in node.outputs if pin.data_type != "exec"]
        self.body_top = HEADER_HEIGHT + EXEC_LANE_HEIGHT
        rows = max(len(self.data_inputs), len(self.data_outputs), 1)
        height = self.body_top + rows * DATA_ROW_HEIGHT + 12.0
        super().__init__(0.0, 0.0, NODE_WIDTH, height)

        self.setPos(node.x, node.y)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setCacheMode(QGraphicsItem.CacheMode.DeviceCoordinateCache)
        self.setZValue(1)

        self.header_color, self.accent_color = self.TYPE_COLORS.get(
            self.data_type, self.TYPE_COLORS["any"]
        )
        self.setBrush(QBrush(QColor("#17212d")))
        self.setPen(QPen(QColor("#40546a"), 1.2))

        self.title_item = self._add_text(
            self._elide(node.name, 174, 10, True),
            QPointF(14, 8),
            174,
            10,
            "#f5f8fc",
            bold=True,
        )
        self.title_item.setData(1, "node-title")
        self.type_item = self._add_text(
            self._elide(self.data_type.upper(), 62, 7, True),
            QPointF(NODE_WIDTH - 78, 11),
            62,
            7,
            self.accent_color,
            bold=True,
        )
        self.type_item.setData(1, "node-type")

        signature = node.metadata.get("signature")
        if isinstance(signature, str) and signature:
            self.signature_item = self._add_text(
                self._elide(signature, NODE_WIDTH - 28, 8, False),
                QPointF(14, 31),
                NODE_WIDTH - 28,
                8,
                "#c3cfdd",
            )
        else:
            self.signature_item = None

        self.pins: dict[str, QPointF] = {}
        self.pin_labels: dict[str, QGraphicsTextItem] = {}

        if self.exec_inputs:
            self._add_pin(
                self.exec_inputs[0],
                QPointF(12, HEADER_HEIGHT + EXEC_LANE_HEIGHT / 2),
                "exec",
                label_side="exec-input",
            )
        if self.exec_outputs:
            self._add_pin(
                self.exec_outputs[0],
                QPointF(NODE_WIDTH - 12, HEADER_HEIGHT + EXEC_LANE_HEIGHT / 2),
                "exec",
                label_side="exec-output",
            )

        for index, pin in enumerate(self.data_inputs):
            y = self.body_top + 15 + index * DATA_ROW_HEIGHT
            self._add_pin(pin, QPointF(0, y), pin.data_type, label_side="data-input")

        for index, pin in enumerate(self.data_outputs):
            y = self.body_top + 15 + index * DATA_ROW_HEIGHT
            self._add_pin(pin, QPointF(NODE_WIDTH, y), pin.data_type, label_side="data-output")

        self.setToolTip(f"{node.name}\nType: {self.data_type}\nID: {node.id}")

    @staticmethod
    def _font(size: int, bold: bool) -> QFont:
        font = QFont("Segoe UI", size)
        font.setBold(bold)
        return font

    @classmethod
    def _elide(cls, text: str, width: int, size: int, bold: bool) -> str:
        return QFontMetrics(cls._font(size, bold)).elidedText(
            text, Qt.TextElideMode.ElideRight, width
        )

    def _add_text(
        self,
        text: str,
        position: QPointF,
        width: float,
        size: int,
        color: str,
        *,
        bold: bool = False,
    ) -> QGraphicsTextItem:
        item = QGraphicsTextItem(text, self)
        item.setDefaultTextColor(QColor(color))
        item.setFont(self._font(size, bold))
        item.setTextWidth(width)
        item.setPos(position)
        item.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        return item

    def _add_pin(
        self,
        pin,
        position: QPointF,
        data_type: str,
        *,
        label_side: str,
    ) -> None:
        color = QColor(self.PIN_COLORS.get(data_type, "#c0cddd"))
        marker = QGraphicsEllipseItem(-6.0, -6.0, 12.0, 12.0, self)
        marker.setPos(position)
        marker.setBrush(QBrush(color))
        marker.setPen(QPen(QColor("#0c131d"), 1.4))
        marker.setData(0, (self.node_id, pin.id))
        marker.setZValue(3)
        self.pins[pin.id] = position

        if label_side == "exec-input":
            label = "Exec In"
            label_position = QPointF(26, position.y() - 8)
            label_width = 76
            label_color = "#e6edf6"
            label_bold = True
        elif label_side == "exec-output":
            label = "Exec Out"
            label_position = QPointF(NODE_WIDTH - 104, position.y() - 8)
            label_width = 78
            label_color = "#e6edf6"
            label_bold = True
        elif label_side == "data-input":
            label = f"{pin.name} : {pin.data_type}"
            label_position = QPointF(14, position.y() - 9)
            label_width = LABEL_WIDTH
            label_color = "#dce6f1"
            label_bold = False
        else:
            label = f"{pin.name}  ·  {pin.data_type}"
            label_position = QPointF(NODE_WIDTH - LABEL_WIDTH - 14, position.y() - 9)
            label_width = LABEL_WIDTH
            label_color = "#dce6f1"
            label_bold = False

        label = self._elide(label, label_width, 8, label_bold)
        text_item = self._add_text(
            label, label_position, label_width, 8, label_color, bold=label_bold
        )
        text_item.setData(1, "pin-label")
        self.pin_labels[pin.id] = text_item

    def paint(self, painter, option, widget=None) -> None:
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect()
        border_color = QColor(self.accent_color if self.isSelected() else "#40546a")
        painter.setPen(QPen(border_color, 2.0 if self.isSelected() else 1.15))
        painter.setBrush(QBrush(QColor("#17212d")))
        painter.drawRoundedRect(rect, 10, 10)

        header = QPainterPath()
        header.moveTo(10, 1)
        header.lineTo(NODE_WIDTH - 10, 1)
        header.quadTo(NODE_WIDTH - 1, 1, NODE_WIDTH - 1, 10)
        header.lineTo(NODE_WIDTH - 1, HEADER_HEIGHT)
        header.lineTo(1, HEADER_HEIGHT)
        header.lineTo(1, 10)
        header.quadTo(1, 1, 10, 1)
        header.closeSubpath()
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(self.header_color)))
        painter.drawPath(header)

        painter.setBrush(QBrush(QColor(self.accent_color)))
        painter.drawRoundedRect(1, 9, 4, HEADER_HEIGHT - 18, 2, 2)

        painter.setPen(QPen(QColor("#3a4b5e"), 1.0))
        painter.drawLine(10, HEADER_HEIGHT, NODE_WIDTH - 10, HEADER_HEIGHT)
        painter.drawLine(10, self.body_top, NODE_WIDTH - 10, self.body_top)

        rows = max(len(self.data_inputs), len(self.data_outputs))
        for index in range(1, rows):
            y = self.body_top + index * DATA_ROW_HEIGHT
            painter.setPen(QPen(QColor("#293746"), 0.7))
            painter.drawLine(14, y, NODE_WIDTH - 14, y)

        if self.isSelected():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(self.accent_color), 1.0, Qt.PenStyle.DashLine))
            painter.drawRoundedRect(rect.adjusted(4, 4, -4, -4), 7, 7)

    def pin_position(self, pin_id: str) -> QPointF:
        return self.mapToScene(self.pins[pin_id])

    def itemChange(self, change, value):
        result = super().itemChange(change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            scene = self.scene()
            if scene is not None and hasattr(scene, "refresh_connections"):
                scene.refresh_connections()
        return result
