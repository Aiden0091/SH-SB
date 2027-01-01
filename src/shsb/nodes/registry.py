"""In-memory Node Definition registry with stable identity and version lookup."""

from __future__ import annotations

from collections.abc import Iterable

from shsb.core.graph import Node
from shsb.nodes.definitions import (
    CONFIG_KEY,
    DEFINITION_VERSION_KEY,
    NODE_METADATA_KEY,
    TYPE_ID_KEY,
    NodeDefinition,
    NodeDefinitionError,
)


class NodeRegistry:
    def __init__(self, definitions: Iterable[NodeDefinition] = ()) -> None:
        self._definitions: dict[tuple[str, int], NodeDefinition] = {}
        self._latest: dict[str, int] = {}
        for definition in definitions:
            self.register(definition)

    def register(self, definition: NodeDefinition) -> None:
        key = (definition.type_id, definition.version)
        if key in self._definitions:
            raise NodeDefinitionError(
                f"Node Definition already registered: {definition.type_id}@{definition.version}"
            )
        self._definitions[key] = definition
        self._latest[definition.type_id] = max(
            definition.version, self._latest.get(definition.type_id, 0)
        )

    def resolve(self, type_id: str, version: int | None = None) -> NodeDefinition:
        if version is None:
            version = self._latest.get(type_id)
        if version is None:
            raise NodeDefinitionError(f"Unknown Node Definition: {type_id}")
        try:
            return self._definitions[(type_id, version)]
        except KeyError as error:
            supported = sorted(v for candidate, v in self._definitions if candidate == type_id)
            raise NodeDefinitionError(
                f"Unsupported Node Definition version: {type_id}@{version}; "
                f"supported versions: {supported}"
            ) from error

    def resolve_node(self, node: Node) -> NodeDefinition:
        metadata = node.metadata.get(NODE_METADATA_KEY)
        if not isinstance(metadata, dict):
            raise NodeDefinitionError(f"Node {node.id} has no Node Definition identity")
        try:
            type_id = str(metadata[TYPE_ID_KEY])
            version = int(metadata[DEFINITION_VERSION_KEY])
        except (KeyError, TypeError, ValueError) as error:
            raise NodeDefinitionError(
                f"Node {node.id} has incomplete Node Definition identity"
            ) from error
        return self.resolve(type_id, version)

    def config_for(self, node: Node) -> dict:
        metadata = node.metadata.get(NODE_METADATA_KEY, {})
        if not isinstance(metadata, dict):
            return {}
        config = metadata.get(CONFIG_KEY, {})
        return dict(config) if isinstance(config, dict) else {}

    def definitions(self) -> tuple[NodeDefinition, ...]:
        return tuple(
            self._definitions[key]
            for key in sorted(self._definitions, key=lambda item: (item[0], item[1]))
        )

    def to_dict(self) -> dict[str, object]:
        """Export only declarative contracts; no Python handlers are serialized."""
        return {
            "registry_schema_version": 1,
            "definitions": [item.to_dict() for item in self.definitions()],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> NodeRegistry:
        if not isinstance(payload, dict) or set(payload) != {
            "registry_schema_version",
            "definitions",
        }:
            raise NodeDefinitionError("Invalid Node Registry document")
        if payload.get("registry_schema_version") != 1:
            raise NodeDefinitionError(
                f"Unsupported Node Registry schema: {payload.get('registry_schema_version')!r}"
            )
        definitions = payload.get("definitions")
        if not isinstance(definitions, list):
            raise NodeDefinitionError("Node Registry definitions must be a list")
        try:
            return cls(NodeDefinition.from_dict(item) for item in definitions)
        except (TypeError, ValueError) as error:
            raise NodeDefinitionError(f"Invalid Node Registry document: {error}") from error

    def __len__(self) -> int:
        return len(self._definitions)
