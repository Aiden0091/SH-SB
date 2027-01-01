"""Selection-aware node properties inspector."""

from PySide6.QtWidgets import QFormLayout, QLabel, QLineEdit, QVBoxLayout, QWidget


class NodeInspector(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("node_inspector")
        self.title = QLabel("Nothing selected")
        self.title.setObjectName("inspector_title")
        self.kind = QLabel("Select a node on the canvas.")
        self.inputs = QLabel("—")
        self.outputs = QLabel("—")
        self.node_id = QLabel("—")
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("Node name")
        form = QFormLayout()
        form.addRow("Name", self.name_edit)
        form.addRow("Inputs", self.inputs)
        form.addRow("Outputs", self.outputs)
        form.addRow("ID", self.node_id)
        layout = QVBoxLayout(self)
        layout.addWidget(self.title)
        layout.addWidget(self.kind)
        layout.addLayout(form)
        layout.addStretch(1)
        self._node = None
        self.on_name_changed = None
        self.name_edit.editingFinished.connect(self._rename)

    def inspect(self, node):
        self._node = node
        if node is None:
            self.title.setText("Nothing selected")
            self.kind.setText("Select a node on the canvas.")
            self.name_edit.setEnabled(False)
            self.name_edit.clear()
            self.inputs.setText("—")
            self.outputs.setText("—")
            self.node_id.setText("—")
            return
        self.title.setText(node.name)
        self.kind.setText("Graph node")
        self.name_edit.setEnabled(True)
        self.name_edit.setText(node.name)
        self.inputs.setText(", ".join(p.name + ": " + p.data_type for p in node.inputs) or "None")
        self.outputs.setText(", ".join(p.name + ": " + p.data_type for p in node.outputs) or "None")
        self.node_id.setText(node.id[:12])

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
