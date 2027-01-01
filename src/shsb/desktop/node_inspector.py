"""Selection-aware Blueprint node inspector with source navigation."""

from PySide6.QtWidgets import (
    QFormLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)


class NodeInspector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("node_inspector")
        self.title = QLabel("Nothing selected")
        self.title.setObjectName("inspector_title")
        self.kind = QLabel("Select a node on the canvas.")
        self.execution = QLabel("—")
        self.inputs = QLabel("—")
        self.outputs = QLabel("—")
        self.node_id = QLabel("—")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Node name")
        self.open_source_button = QPushButton("Open Python Source")
        self.open_source_button.setObjectName("open_node_source")
        self.open_source_button.setEnabled(False)

        form = QFormLayout()
        form.addRow("Name", self.name_edit)
        form.addRow("Execution", self.execution)
        form.addRow("Data Inputs", self.inputs)
        form.addRow("Data Outputs", self.outputs)
        form.addRow("ID", self.node_id)
        layout = QVBoxLayout(self)
        layout.addWidget(self.title)
        layout.addWidget(self.kind)
        layout.addLayout(form)
        layout.addWidget(self.open_source_button)
        layout.addStretch(1)

        self._node = None
        self.on_name_changed = None
        self.on_open_source = None
        self.name_edit.editingFinished.connect(self._rename)
        self.open_source_button.clicked.connect(self._open_source)

    def inspect(self, node):
        self._node = node
        if node is None:
            self.title.setText("Nothing selected")
            self.kind.setText("Select a node on the canvas.")
            self.name_edit.setEnabled(False)
            self.name_edit.clear()
            self.execution.setText("—")
            self.inputs.setText("—")
            self.outputs.setText("—")
            self.node_id.setText("—")
            self.open_source_button.setEnabled(False)
            return

        self.title.setText(node.name)
        kind = node.metadata.get("kind") or node.metadata.get("node_type") or "Graph node"
        self.kind.setText(str(kind).replace("_", " ").title())
        self.name_edit.setEnabled(True)
        self.name_edit.setText(node.name)
        exec_inputs = [pin.name for pin in node.inputs if pin.data_type == "exec"]
        exec_outputs = [pin.name for pin in node.outputs if pin.data_type == "exec"]
        self.execution.setText(
            (" / ".join(exec_inputs) or "No input")
            + "  →  "
            + (" / ".join(exec_outputs) or "No output")
        )
        data_inputs = [pin for pin in node.inputs if pin.data_type != "exec"]
        data_outputs = [pin for pin in node.outputs if pin.data_type != "exec"]
        self.inputs.setText(
            ", ".join(pin.name + ": " + pin.data_type for pin in data_inputs) or "None"
        )
        self.outputs.setText(
            ", ".join(pin.name + ": " + pin.data_type for pin in data_outputs) or "None"
        )
        self.node_id.setText(node.id[:12])
        source_path = node.metadata.get("source_path")
        self.open_source_button.setEnabled(
            isinstance(source_path, str) and source_path.lower().endswith(".py")
        )

    def _rename(self):
        if self._node is None:
            return
        requested_name = self.name_edit.text().strip()
        if not requested_name:
            self.name_edit.setText(self._node.name)
            return
        if requested_name == self._node.name:
            return
        if self.on_name_changed is None:
            self._node.name = requested_name
            self.inspect(self._node)
        else:
            self.on_name_changed(self._node, requested_name)

    def _open_source(self):
        if self._node is not None and self.on_open_source is not None:
            self.on_open_source(self._node)
