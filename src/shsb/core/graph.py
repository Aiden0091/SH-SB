"""Qt-independent graph domain, commands and JSON persistence."""

from __future__ import annotations

import json
import os
import tempfile
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from uuid import uuid4


class GraphValidationError(ValueError):
    """A graph mutation or document violates a domain invariant."""


class PinDirection(StrEnum):
    INPUT = "input"
    OUTPUT = "output"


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
    x: float = 0
    y: float = 0
    inputs: list[Pin] = field(default_factory=list)
    outputs: list[Pin] = field(default_factory=list)
    group_id: str | None = None

    @classmethod
    def create(cls, name: str = "Node", x: float = 0, y: float = 0, data_type: str = "any") -> Node:
        return cls(
            uuid4().hex,
            name,
            x,
            y,
            [Pin("in", "Input", PinDirection.INPUT, data_type)],
            [Pin("out", "Output", PinDirection.OUTPUT, data_type)],
        )

    def pin(self, pin_id: str) -> Pin:
        for pin in self.inputs + self.outputs:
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
    def create(cls, source: tuple[str, str], target: tuple[str, str]) -> Connection:
        return cls(uuid4().hex, source[0], source[1], target[0], target[1])


@dataclass(slots=True)
class NodeGroup:
    id: str
    name: str
    node_ids: list[str]


@dataclass(slots=True)
class Graph:
    schema_version: int = 1
    nodes: dict[str, Node] = field(default_factory=dict)
    connections: dict[str, Connection] = field(default_factory=dict)
    groups: dict[str, NodeGroup] = field(default_factory=dict)

    def add_node(self, node: Node) -> None:
        if node.id in self.nodes:
            raise GraphValidationError(f"Duplicate node id: {node.id}")
        self.nodes[node.id] = node

    def remove_node(self, node_id: str) -> tuple[Node, list[Connection]]:
        if node_id not in self.nodes:
            raise GraphValidationError(f"Unknown node: {node_id}")
        node = self.nodes.pop(node_id)
        removed = [
            edge
            for edge in self.connections.values()
            if edge.source_node_id == node_id or edge.target_node_id == node_id
        ]
        for edge in removed:
            self.connections.pop(edge.id)
        for group in self.groups.values():
            if node_id in group.node_ids:
                group.node_ids.remove(node_id)
        return node, removed

    def add_connection(self, edge: Connection) -> None:
        if edge.id in self.connections:
            raise GraphValidationError(f"Duplicate connection id: {edge.id}")
        try:
            source = self.nodes[edge.source_node_id]
            target = self.nodes[edge.target_node_id]
        except KeyError as error:
            raise GraphValidationError("Connection references an unknown node") from error
        source_pin, target_pin = source.pin(edge.source_pin_id), target.pin(edge.target_pin_id)
        if source_pin.direction is not PinDirection.OUTPUT:
            raise GraphValidationError("Connection source must be an output pin")
        if target_pin.direction is not PinDirection.INPUT:
            raise GraphValidationError("Connection target must be an input pin")
        if source.id == target.id:
            raise GraphValidationError("Self-connections are not supported")
        if source_pin.data_type != "any" and target_pin.data_type != "any":
            if source_pin.data_type != target_pin.data_type:
                raise GraphValidationError("Incompatible pin types")
        if any(
            (item.source_node_id, item.source_pin_id, item.target_node_id, item.target_pin_id)
            == (edge.source_node_id, edge.source_pin_id, edge.target_node_id, edge.target_pin_id)
            for item in self.connections.values()
        ):
            raise GraphValidationError("Duplicate connection")
        self.connections[edge.id] = edge

    def add_group(self, group: NodeGroup) -> None:
        if group.id in self.groups or len(group.node_ids) < 2:
            raise GraphValidationError("Invalid or duplicate group")
        if len(set(group.node_ids)) != len(group.node_ids):
            raise GraphValidationError("Group contains duplicate nodes")
        if any(item not in self.nodes or self.nodes[item].group_id for item in group.node_ids):
            raise GraphValidationError("Group has unknown or already grouped nodes")
        self.groups[group.id] = group
        for node_id in group.node_ids:
            self.nodes[node_id].group_id = group.id

    def validate(self) -> list[str]:
        errors = []
        for edge in self.connections.values():
            try:
                source, target = self.nodes[edge.source_node_id], self.nodes[edge.target_node_id]
                out_pin, in_pin = source.pin(edge.source_pin_id), target.pin(edge.target_pin_id)
                if (
                    out_pin.direction is not PinDirection.OUTPUT
                    or in_pin.direction is not PinDirection.INPUT
                ):
                    errors.append(f"Invalid direction in connection {edge.id}")
                if (
                    out_pin.data_type != "any"
                    and in_pin.data_type != "any"
                    and out_pin.data_type != in_pin.data_type
                ):
                    errors.append(f"Incompatible types in connection {edge.id}")
            except (KeyError, GraphValidationError):
                errors.append(f"Invalid endpoint in connection {edge.id}")
        return errors

    def to_dict(self) -> dict:
        def pin_dict(pin: Pin) -> dict:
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
                    "id": n.id,
                    "name": n.name,
                    "x": n.x,
                    "y": n.y,
                    "group_id": n.group_id,
                    "inputs": [pin_dict(p) for p in n.inputs],
                    "outputs": [pin_dict(p) for p in n.outputs],
                }
                for n in sorted(self.nodes.values(), key=lambda item: item.id)
            ],
            "connections": [
                {
                    "id": e.id,
                    "source_node_id": e.source_node_id,
                    "source_pin_id": e.source_pin_id,
                    "target_node_id": e.target_node_id,
                    "target_pin_id": e.target_pin_id,
                }
                for e in sorted(self.connections.values(), key=lambda item: item.id)
            ],
            "groups": [
                {"id": g.id, "name": g.name, "node_ids": sorted(g.node_ids)}
                for g in sorted(self.groups.values(), key=lambda item: item.id)
            ],
        }

    @classmethod
    def from_dict(cls, data: dict) -> Graph:
        if data.get("schema_version") != 1:
            raise GraphValidationError("Unsupported graph schema version")
        graph = cls()
        for raw in data.get("nodes", []):

            def pins(key: str, direction: PinDirection) -> list[Pin]:
                return [
                    Pin(str(p["id"]), str(p["name"]), direction, str(p.get("data_type", "any")))
                    for p in raw.get(key, [])
                ]

            graph.add_node(
                Node(
                    str(raw["id"]),
                    str(raw["name"]),
                    float(raw.get("x", 0)),
                    float(raw.get("y", 0)),
                    pins("inputs", PinDirection.INPUT),
                    pins("outputs", PinDirection.OUTPUT),
                    raw.get("group_id"),
                )
            )
        for raw in data.get("connections", []):
            graph.add_connection(
                Connection(
                    str(raw["id"]),
                    str(raw["source_node_id"]),
                    str(raw["source_pin_id"]),
                    str(raw["target_node_id"]),
                    str(raw["target_pin_id"]),
                )
            )
        for raw in data.get("groups", []):
            graph.add_group(
                NodeGroup(str(raw["id"]), str(raw["name"]), [str(item) for item in raw["node_ids"]])
            )
        if graph.validate():
            raise GraphValidationError("; ".join(graph.validate()))
        return graph


class CommandStack:
    """Snapshot-based bounded undo/redo for graph edits."""

    def __init__(self, graph: Graph, limit: int = 200) -> None:
        self.graph, self.limit = graph, limit
        self._undo: list[dict] = []
        self._redo: list[dict] = []

    def execute(self, operation) -> None:
        self._undo.append(self.graph.to_dict())
        self._undo = self._undo[-self.limit :]
        operation(self.graph)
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


class GraphStore:
    @staticmethod
    def save(graph: Graph, path: str | Path) -> None:
        target = Path(path)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary: Path | None = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=target.parent, delete=False, suffix=".tmp"
            ) as stream:
                temporary = Path(stream.name)
                json.dump(graph.to_dict(), stream, ensure_ascii=False, indent=2)
                stream.flush()
                os.fsync(stream.fileno())
            temporary.replace(target)
        finally:
            if temporary is not None and temporary.exists():
                temporary.unlink()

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
