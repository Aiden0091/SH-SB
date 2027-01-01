"""Qt-independent graph domain, commands and JSON persistence."""

from __future__ import annotations

import json
import math
import os
import tempfile
from collections.abc import Callable
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from uuid import uuid4


class GraphValidationError(ValueError):
    """A graph mutation or document violates a domain invariant."""


class PinDirection(StrEnum):
    INPUT = "input"
    OUTPUT = "output"


def pin_types_compatible(source_type: str, target_type: str) -> bool:
    """Keep execution flow separate; Python data values are dynamically typed.

    Data annotations describe intent and editor hints, not runtime restrictions.
    Python permits rebinding a variable to a value of another type, so any data
    output may feed any data input. The reserved exec type is the only
    connection-family boundary.
    """
    return (source_type == "exec") == (target_type == "exec")


@dataclass(slots=True)
class Pin:
    id: str
    name: str
    direction: PinDirection
    data_type: str = "any"


@dataclass(slots=True)
class Node:
    id: str
    name: str
    x: float = 0.0
    y: float = 0.0
    inputs: list[Pin] = field(default_factory=list)
    outputs: list[Pin] = field(default_factory=list)
    group_id: str | None = None
    metadata: dict[str, object] = field(default_factory=dict)

    @classmethod
    def create(
        cls,
        name: str = "Node",
        x: float = 0.0,
        y: float = 0.0,
        data_type: str = "any",
    ) -> Node:
        return cls(
            id=uuid4().hex,
            name=name,
            x=x,
            y=y,
            inputs=[Pin("in", "Input", PinDirection.INPUT, data_type)],
            outputs=[Pin("out", "Output", PinDirection.OUTPUT, data_type)],
        )

    def pin(self, pin_id: str) -> Pin:
        for pin in (*self.inputs, *self.outputs):
            if pin.id == pin_id:
                return pin
        raise GraphValidationError(f"Unknown pin {pin_id!r} on node {self.id!r}")


@dataclass(slots=True)
class Connection:
    id: str
    source_node_id: str
    source_pin_id: str
    target_node_id: str
    target_pin_id: str

    @classmethod
    def create(
        cls,
        source: tuple[str, str],
        target: tuple[str, str],
    ) -> Connection:
        return cls(
            id=uuid4().hex,
            source_node_id=source[0],
            source_pin_id=source[1],
            target_node_id=target[0],
            target_pin_id=target[1],
        )


@dataclass(slots=True)
class NodeGroup:
    id: str
    name: str
    node_ids: list[str]


@dataclass(slots=True)
class Graph:
    """Mutable graph aggregate that enforces graph invariants."""

    schema_version: int = 1
    nodes: dict[str, Node] = field(default_factory=dict)
    connections: dict[str, Connection] = field(default_factory=dict)
    groups: dict[str, NodeGroup] = field(default_factory=dict)

    def add_node(self, node: Node) -> None:
        if not node.id.strip():
            raise GraphValidationError("Node id cannot be empty")
        if not node.name.strip():
            raise GraphValidationError("Node name cannot be empty")
        if not math.isfinite(node.x) or not math.isfinite(node.y):
            raise GraphValidationError("Node coordinates must be finite numbers")
        if node.id in self.nodes:
            raise GraphValidationError(f"Duplicate node id: {node.id}")
        self._validate_node_pins(node)
        self.nodes[node.id] = node

    @staticmethod
    def _validate_node_pins(node: Node) -> None:
        pins = [*node.inputs, *node.outputs]
        pin_ids = [pin.id for pin in pins]
        if any(not pin_id.strip() for pin_id in pin_ids):
            raise GraphValidationError(f"Node {node.id} has an empty pin id")
        if len(pin_ids) != len(set(pin_ids)):
            raise GraphValidationError(f"Node {node.id} has duplicate pin ids")
        if any(not pin.name.strip() or not pin.data_type.strip() for pin in pins):
            raise GraphValidationError(f"Node {node.id} has an invalid pin definition")
        if any(pin.direction is not PinDirection.INPUT for pin in node.inputs):
            raise GraphValidationError(f"Node {node.id} has an invalid input pin direction")
        if any(pin.direction is not PinDirection.OUTPUT for pin in node.outputs):
            raise GraphValidationError(f"Node {node.id} has an invalid output pin direction")
        if not isinstance(node.metadata, dict):
            raise GraphValidationError(f"Node {node.id} metadata must be an object")
        try:
            json.dumps(node.metadata, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as error:
            raise GraphValidationError(
                f"Node {node.id} metadata is not JSON serializable"
            ) from error

    def remove_node(self, node_id: str) -> tuple[Node, list[Connection]]:
        if node_id not in self.nodes:
            raise GraphValidationError(f"Unknown node: {node_id}")

        node = self.nodes.pop(node_id)
        removed_connections = [
            edge
            for edge in self.connections.values()
            if edge.source_node_id == node_id or edge.target_node_id == node_id
        ]
        for edge in removed_connections:
            self.connections.pop(edge.id)

        for group_id, group in list(self.groups.items()):
            if node_id not in group.node_ids:
                continue
            group.node_ids.remove(node_id)
            if len(group.node_ids) < 2:
                self.groups.pop(group_id)
                for remaining_id in group.node_ids:
                    self.nodes[remaining_id].group_id = None

        node.group_id = None
        return node, removed_connections

    def add_connection(self, edge: Connection) -> None:
        if not edge.id.strip():
            raise GraphValidationError("Connection id cannot be empty")
        if edge.id in self.connections:
            raise GraphValidationError(f"Duplicate connection id: {edge.id}")

        try:
            source = self.nodes[edge.source_node_id]
            target = self.nodes[edge.target_node_id]
        except KeyError as error:
            raise GraphValidationError("Connection references an unknown node") from error

        source_pin = source.pin(edge.source_pin_id)
        target_pin = target.pin(edge.target_pin_id)

        if source_pin.direction is not PinDirection.OUTPUT:
            raise GraphValidationError("Connection source must be an output pin")
        if target_pin.direction is not PinDirection.INPUT:
            raise GraphValidationError("Connection target must be an input pin")
        if source.id == target.id:
            raise GraphValidationError("Self-connections are not supported")
        if not pin_types_compatible(source_pin.data_type, target_pin.data_type):
            raise GraphValidationError(
                f"Incompatible pin types: {source_pin.data_type} -> {target_pin.data_type}"
            )

        endpoints = (
            edge.source_node_id,
            edge.source_pin_id,
            edge.target_node_id,
            edge.target_pin_id,
        )
        if any(
            (
                existing.source_node_id,
                existing.source_pin_id,
                existing.target_node_id,
                existing.target_pin_id,
            )
            == endpoints
            for existing in self.connections.values()
        ):
            raise GraphValidationError("Duplicate connection")

        self.connections[edge.id] = edge

    def add_group(self, group: NodeGroup) -> None:
        if not group.id.strip() or not group.name.strip():
            raise GraphValidationError("Group id and name cannot be empty")
        if group.id in self.groups:
            raise GraphValidationError(f"Duplicate group id: {group.id}")
        if len(group.node_ids) < 2:
            raise GraphValidationError("A group must contain at least two nodes")
        if len(set(group.node_ids)) != len(group.node_ids):
            raise GraphValidationError("Group contains duplicate node ids")
        if any(
            node_id not in self.nodes or self.nodes[node_id].group_id is not None
            for node_id in group.node_ids
        ):
            raise GraphValidationError("Group contains unknown or already grouped nodes")

        self.groups[group.id] = group
        for node_id in group.node_ids:
            self.nodes[node_id].group_id = group.id

    def validate(self) -> list[str]:
        errors: list[str] = []

        for node in self.nodes.values():
            try:
                self._validate_node_pins(node)
            except GraphValidationError as error:
                errors.append(str(error))
            if not node.name.strip():
                errors.append(f"Node {node.id} has an empty name")
            if not math.isfinite(node.x) or not math.isfinite(node.y):
                errors.append(f"Node {node.id} has non-finite coordinates")
            try:
                json.dumps(node.metadata, ensure_ascii=False, allow_nan=False)
            except (TypeError, ValueError):
                errors.append(f"Node {node.id} metadata is not JSON serializable")

        for edge in self.connections.values():
            try:
                source = self.nodes[edge.source_node_id]
                target = self.nodes[edge.target_node_id]
                source_pin = source.pin(edge.source_pin_id)
                target_pin = target.pin(edge.target_pin_id)
            except (KeyError, GraphValidationError):
                errors.append(f"Invalid endpoint in connection {edge.id}")
                continue

            if source_pin.direction is not PinDirection.OUTPUT:
                errors.append(f"Invalid source direction in connection {edge.id}")
            if target_pin.direction is not PinDirection.INPUT:
                errors.append(f"Invalid target direction in connection {edge.id}")
            if not pin_types_compatible(source_pin.data_type, target_pin.data_type):
                errors.append(f"Incompatible types in connection {edge.id}")

        for group in self.groups.values():
            if len(group.node_ids) < 2 or len(set(group.node_ids)) != len(group.node_ids):
                errors.append(f"Invalid membership in group {group.id}")
                continue
            for node_id in group.node_ids:
                node = self.nodes.get(node_id)
                if node is None or node.group_id != group.id:
                    errors.append(f"Inconsistent membership in group {group.id}")

        for node in self.nodes.values():
            if node.group_id is not None:
                group = self.groups.get(node.group_id)
                if group is None or node.id not in group.node_ids:
                    errors.append(f"Node {node.id} references an invalid group")

        return errors

    def to_dict(self) -> dict:
        def serialize_pin(pin: Pin) -> dict:
            return {
                "id": pin.id,
                "name": pin.name,
                "direction": pin.direction.value,
                "data_type": pin.data_type,
            }

        return {
            "schema_version": self.schema_version,
            "nodes": [
                {
                    "id": node.id,
                    "name": node.name,
                    "x": node.x,
                    "y": node.y,
                    "group_id": node.group_id,
                    "metadata": node.metadata,
                    "inputs": [serialize_pin(pin) for pin in node.inputs],
                    "outputs": [serialize_pin(pin) for pin in node.outputs],
                }
                for node in sorted(self.nodes.values(), key=lambda item: item.id)
            ],
            "connections": [
                {
                    "id": edge.id,
                    "source_node_id": edge.source_node_id,
                    "source_pin_id": edge.source_pin_id,
                    "target_node_id": edge.target_node_id,
                    "target_pin_id": edge.target_pin_id,
                }
                for edge in sorted(self.connections.values(), key=lambda item: item.id)
            ],
            "groups": [
                {
                    "id": group.id,
                    "name": group.name,
                    "node_ids": sorted(group.node_ids),
                }
                for group in sorted(self.groups.values(), key=lambda item: item.id)
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> Graph:
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise GraphValidationError("Unsupported graph document or schema version")

        graph = cls()
        expected_group_ids: dict[str, str | None] = {}

        for raw in data.get("nodes", []):

            def deserialize_pins(key: str, direction: PinDirection) -> list[Pin]:
                return [
                    Pin(
                        id=str(pin["id"]),
                        name=str(pin["name"]),
                        direction=direction,
                        data_type=str(pin.get("data_type", "any")),
                    )
                    for pin in raw.get(key, [])
                ]

            node_id = str(raw["id"])
            raw_metadata = raw.get("metadata", {})
            if not isinstance(raw_metadata, dict):
                raise GraphValidationError(f"Node {node_id} metadata must be an object")
            expected_group_ids[node_id] = raw.get("group_id")
            graph.add_node(
                Node(
                    id=node_id,
                    name=str(raw["name"]),
                    x=float(raw.get("x", 0)),
                    y=float(raw.get("y", 0)),
                    inputs=deserialize_pins("inputs", PinDirection.INPUT),
                    outputs=deserialize_pins("outputs", PinDirection.OUTPUT),
                    metadata=dict(raw_metadata),
                )
            )

        for raw in data.get("connections", []):
            graph.add_connection(
                Connection(
                    id=str(raw["id"]),
                    source_node_id=str(raw["source_node_id"]),
                    source_pin_id=str(raw["source_pin_id"]),
                    target_node_id=str(raw["target_node_id"]),
                    target_pin_id=str(raw["target_pin_id"]),
                )
            )

        for raw in data.get("groups", []):
            graph.add_group(
                NodeGroup(
                    id=str(raw["id"]),
                    name=str(raw["name"]),
                    node_ids=[str(node_id) for node_id in raw["node_ids"]],
                )
            )

        for node_id, expected_group_id in expected_group_ids.items():
            if graph.nodes[node_id].group_id != expected_group_id:
                raise GraphValidationError(
                    f"Node {node_id} has an inconsistent serialized group reference"
                )

        validation_errors = graph.validate()
        if validation_errors:
            raise GraphValidationError("; ".join(validation_errors))
        return graph


class CommandStack:
    """Bounded snapshot history for transactional graph editing."""

    def __init__(self, graph: Graph, limit: int = 200) -> None:
        if limit < 1:
            raise ValueError("Command history limit must be positive")
        self.graph = graph
        self.limit = limit
        self._undo: list[dict] = []
        self._redo: list[dict] = []

    def execute(self, operation: Callable[[Graph], None]) -> None:
        before = self.graph.to_dict()
        try:
            operation(self.graph)
        except Exception:
            self._restore(before)
            raise

        if self.graph.to_dict() == before:
            return

        self._undo.append(before)
        self._undo = self._undo[-self.limit :]
        self._redo.clear()

    def clear(self) -> None:
        """Clear history after an external source-of-truth refresh."""
        self._undo.clear()
        self._redo.clear()

    def undo(self) -> bool:
        if not self._undo:
            return False
        self._redo.append(self.graph.to_dict())
        self._restore(self._undo.pop())
        return True

    def redo(self) -> bool:
        if not self._redo:
            return False
        self._undo.append(self.graph.to_dict())
        self._restore(self._redo.pop())
        return True

    def _restore(self, snapshot: dict) -> None:
        restored = Graph.from_dict(snapshot)
        self.graph.nodes = restored.nodes
        self.graph.connections = restored.connections
        self.graph.groups = restored.groups
        self.graph.schema_version = restored.schema_version


class GraphStore:
    """Persist and validate versioned JSON graph documents."""

    @staticmethod
    def save(graph: Graph, path: str | Path) -> None:
        validation_errors = graph.validate()
        if validation_errors:
            raise GraphValidationError("; ".join(validation_errors))

        destination = Path(path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        temporary_path: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w",
                encoding="utf-8",
                dir=destination.parent,
                prefix=f".{destination.name}.",
                suffix=".tmp",
                delete=False,
            ) as stream:
                temporary_path = Path(stream.name)
                json.dump(graph.to_dict(), stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            temporary_path.replace(destination)
        finally:
            if temporary_path is not None and temporary_path.exists():
                temporary_path.unlink()

    @staticmethod
    def load(path: str | Path) -> Graph:
        try:
            payload = json.loads(Path(path).read_text(encoding="utf-8"))
            if not isinstance(payload, dict):
                raise GraphValidationError("Graph document must be a JSON object")
            return Graph.from_dict(payload)
        except (OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
            if isinstance(error, GraphValidationError):
                raise
            raise GraphValidationError(f"Unable to load graph: {error}") from error
