"""Blueprint-style node visuals with separate execution and data pin lanes."""

from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import QGraphicsEllipseItem, QGraphicsItem, QGraphicsRectItem, QGraphicsTextItem

from shsb.core.graph import Node

NODE_WIDTH = 236.0
DATA_ROW_HEIGHT = 25.0


class BlueprintNodeItem(QGraphicsRectItem):
    """Visual node: execution pins on the top lane and typed data pins on both sides."""

    def __init__(self, node: Node) -> None:
        self.node_id = node.id
        self.data_type = node.metadata.get(
            "node_type",
            next((pin.data_type for pin in node.inputs if pin.data_type != "exec"), "any"),
        )
        self.exec_inputs = [pin for pin in node.inputs if pin.data_type == "exec"]
        self.exec_outputs = [pin for pin in node.outputs if pin.data_type == "exec"]
        self.data_inputs = [pin for pin in node.inputs if pin.data_type != "exec"]
        self.data_outputs = [pin for pin in node.outputs if pin.data_type != "exec"]
        rows = max(len(self.data_inputs), len(self.data_outputs), 1)
        self.header_height = 48.0
        self.flow_lane_height = 31.0 if self.exec_inputs or self.exec_outputs else 0.0
        self.body_top = self.header_height + self.flow_lane_height
        height = self.body_top + rows * DATA_ROW_HEIGHT + 13.0
        super().__init__(0.0, 0.0, NODE_WIDTH, height)

        self.setObjectName if hasattr(self, "setObjectName") else None
        self.setPos(node.x, node.y)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges)
        self.setZValue(1)

        colors = {
            "any": ("#334155", "#9aaec5"),
            "bool": ("#5a4320", "#edb85b"),
            "int": ("#163f5b", "#50bce8"),
            "float": ("#44345f", "#b79af3"),
            "str": ("#18483f", "#5bc9a7"),
            "module": ("#23465c", "#58b9df"),
            "function": ("#2e4770", "#8bb2f4"),
            "function_definition": ("#2e4770", "#8bb2f4"),
            "callable": ("#4b3768", "#c3a0ff"),
            "asset": ("#45515e", "#aab7c5"),
        }
        self.header_color, self.accent_color = colors.get(self.data_type, colors["any"])
        self.setBrush(QBrush(QColor("#1d2733")))
        self.setPen(QPen(QColor("#40546b"), 1.1))

        title = QGraphicsTextItem(node.name, self)
        title.setDefaultTextColor(QColor("#f3f6fb"))
        title.setFont(self._font(10, True))
        title.setPos(12, 8)
        title.setTextWidth(NODE_WIDTH - 24)

        signature = node.metadata.get("signature")
        if isinstance(signature, str) and signature:
            subtitle = QGraphicsTextItem(signature, self)
            subtitle.setDefaultTextColor(QColor("#c0cad8"))
            subtitle.setFont(self._font(8, False))
            subtitle.setPos(12, 28)
            subtitle.setTextWidth(NODE_WIDTH - 24)

        self.pins: dict[str, QPointF] = {}
        if self.exec_inputs:
            self._add_pin(
                self.exec_inputs[0],
                QPointF(40, self.header_height + self.flow_lane_height / 2),
                "EXEC",
                QColor("#e5edf7"),
                label_side="above",
            )
        if self.exec_outputs:
            self._add_pin(
                self.exec_outputs[0],
                QPointF(NODE_WIDTH - 40, self.header_height + self.flow_lane_height / 2),
                "EXEC",
                QColor("#e5edf7"),
                label_side="above",
            )

        for index, pin in enumerate(self.data_inputs):
            y = self.body_top + 12 + index * DATA_ROW_HEIGHT
            self._add_pin(pin, QPointF(0, y), pin.data_type, self._pin_color(pin.data_type), "right")
        for index, pin in enumerate(self.data_outputs):
            y = self.body_top + 12 + index * DATA_ROW_HEIGHT
            self._add_pin(
                pin, QPointF(NODE_WIDTH, y), pin.data_type, self._pin_color(pin.data_type), "left"
            )

        self.setToolTip(f"{node.name}\nType: {self.data_type}\nID: {node.id}")

    @staticmethod
    def _font(size: int, bold: bool):
        from PySide6.QtGui import QFont

        font = QFont("Segoe UI", size)
        font.setBold(bold)
        return font

    @staticmethod
    def _pin_color(data_type: str) -> QColor:
        colors = {
            "any": "#a6b5c8",
            "bool": "#edb85b",
            "int": "#50bce8",
            "float": "#b79af3",
            "str": "#5bc9a7",
            "exec": "#e5edf7",
        }
        return QColor(colors.get(data_type, "#b7c7d8"))

    def _add_pin(
        self,
        pin,
        position: QPointF,
        data_type: str,
        color: QColor,
        label_side: str,
    ) -> None:
        marker = QGraphicsEllipseItem(-5.5, -5.5, 11, 11, self)
        marker.setPos(position)
        marker.setBrush(QBrush(color))
        marker.setPen(QPen(QColor("#111923"), 1.2))
        marker.setData(0, (self.node_id, pin.id))
        self.pins[pin.id] = position

        label = QGraphicsTextItem(pin.name, self)
        label.setDefaultTextColor(QColor("#d5deea"))
        label.setFont(self._font(8, data_type == "exec"))
        if label_side == "right":
            label.setPos(position.x() + 10, position.y() - 10)
            label.setTextWidth(NODE_WIDTH / 2 - 18)
        elif label_side == "left":
            label.setTextWidth(NODE_WIDTH / 2 - 18)
            label.setPos(position.x() - NODE_WIDTH / 2 + 8, position.y() - 10)
        else:
            label.setTextWidth(50)
            label.setPos(position.x() - 25, position.y() - 25)

    def paint(self, painter, option, widget=None):
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(QPen(QColor(self.accent_color), 2.0 if self.isSelected() else 1.1))
        painter.setBrush(QBrush(QColor("#1d2733")))
        painter.drawRoundedRect(self.rect(), 10, 10)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(QColor(self.header_color)))
        painter.drawRoundedRect(
            self.rect().adjusted(1, 1, -1, -(self.rect().height() - self.header_height)),
            9,
            9,
        )
        if self.flow_lane_height:
            painter.setPen(QPen(QColor("#3b4b5d"), 1))
            painter.drawLine(
                12,
                self.header_height,
                self.rect().width() - 12,
                self.header_height,
            )
        painter.setPen(QPen(QColor("#eaf2fb"), 1, Qt.PenStyle.DashLine))
        if self.isSelected():
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(self.rect().adjusted(3, 3, -3, -3), 8, 8)

    def pin_position(self, pin_id: str) -> QPointF:
        return self.mapToScene(self.pins[pin_id])

    def itemChange(self, change, value):
        result = super().itemChange(change, value)
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            scene = self.scene()
            if scene is not None and hasattr(scene, "refresh_connections"):
                scene.refresh_connections()
        return result
