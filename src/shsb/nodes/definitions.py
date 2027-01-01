"""Versioned Node Definition contract. Definitions contain metadata, never serialized code."""

from __future__ import annotations  # noqa: I001

import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from ..core.graph import Node, Pin, PinDirection
from ..ir.types import ANY, TypeDescriptor


NODE_METADATA_KEY = "shsb"
TYPE_ID_KEY = "type_id"
DEFINITION_VERSION_KEY = "definition_version"
CONFIG_KEY = "config"


class PinFamily(StrEnum):
    EXECUTION = "execution"
    DATA = "data"


class NodeSemantics(StrEnum):
    ENTRY = "entry"
    EFFECT = "effect"
    TERMINATOR = "terminator"
    PURE_EXPRESSION = "pure_expression"
    CONTROL_FLOW = "control_flow"


class NodeDefinitionError(ValueError):
    """A Node Definition or instance violates its contract."""


@dataclass(frozen=True, slots=True)
class PinDefinition:
    pin_id: str
    name: str
    direction: PinDirection
    family: PinFamily
    type_descriptor: TypeDescriptor = ANY
    required: bool = False
    default_value: object | None = None

    def __post_init__(self) -> None:
        if not self.pin_id.strip() or not self.name.strip():
            raise NodeDefinitionError("Pin id and name must be non-empty")
        if self.family is PinFamily.EXECUTION and self.default_value is not None:
            raise NodeDefinitionError("Execution pins cannot have data defaults")
        if self.family is PinFamily.EXECUTION and self.type_descriptor.kind.value != "any":
            raise NodeDefinitionError("Execution pins cannot declare a data type")
        if self.family is PinFamily.DATA and self.default_value is not None:
            try:
                json.dumps(self.default_value, allow_nan=False)
            except (TypeError, ValueError) as error:
                raise NodeDefinitionError("Pin default must be JSON serializable") from error

    def graph_data_type(self) -> str:
        if self.family is PinFamily.EXECUTION:
            return "exec"
        return self.type_descriptor.to_graph_annotation()

    def to_dict(self) -> dict[str, object]:
        return {
            "pin_id": self.pin_id,
            "name": self.name,
            "direction": self.direction.value,
            "family": self.family.value,
            "type_descriptor": self.type_descriptor.to_dict(),
            "required": self.required,
            "default_value": self.default_value,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> PinDefinition:
        allowed = {
            "pin_id",
            "name",
            "direction",
            "family",
            "type_descriptor",
            "required",
            "default_value",
        }
        if not isinstance(payload, dict) or set(payload) - allowed:
            raise NodeDefinitionError("Invalid Pin Definition fields")
        try:
            return cls(
                pin_id=str(payload["pin_id"]),
                name=str(payload["name"]),
                direction=PinDirection(str(payload["direction"])),
                family=PinFamily(str(payload["family"])),
                type_descriptor=TypeDescriptor.from_dict(
                    payload.get("type_descriptor", {"kind": "any"})
                ),
                required=bool(payload.get("required", False)),
                default_value=payload.get("default_value"),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise NodeDefinitionError(f"Invalid Pin Definition: {error}") from error


@dataclass(frozen=True, slots=True)
class NodeDefinition:
    type_id: str
    version: int
    display_name: str
    category: str
    description: str
    semantics: NodeSemantics
    input_pins: tuple[PinDefinition, ...] = ()
    output_pins: tuple[PinDefinition, ...] = ()
    lowering_key: str | None = None
    required_config_keys: frozenset[str] = frozenset()
    allowed_config_keys: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        if not self.type_id or "." not in self.type_id:
            raise NodeDefinitionError("type_id must be a namespaced identifier")
        if self.version < 1:
            raise NodeDefinitionError("Node Definition version must be positive")
        if not self.display_name.strip() or not self.category.strip():
            raise NodeDefinitionError("Node Definition display name and category are required")
        all_pins = (*self.input_pins, *self.output_pins)
        ids = [pin.pin_id for pin in all_pins]
        if len(ids) != len(set(ids)):
            raise NodeDefinitionError(f"Duplicate pin id in definition {self.type_id}")
        if any(pin.direction is not PinDirection.INPUT for pin in self.input_pins):
            raise NodeDefinitionError("input_pins must contain only input-direction pins")
        if any(pin.direction is not PinDirection.OUTPUT for pin in self.output_pins):
            raise NodeDefinitionError("output_pins must contain only output-direction pins")
        if not self.required_config_keys.issubset(self.allowed_config_keys):
            raise NodeDefinitionError(
                "Required config keys must be included in allowed_config_keys"
            )

    def instantiate(
        self,
        name: str | None = None,
        *,
        x: float = 0.0,
        y: float = 0.0,
        config: dict[str, Any] | None = None,
    ) -> Node:
        config = {} if config is None else dict(config)
        errors = self.validate_config(config)
        if errors:
            raise NodeDefinitionError("; ".join(errors))
        node = Node.create(name or self.display_name, x=x, y=y)
        node.inputs = [
            Pin(pin.pin_id, pin.name, pin.direction, pin.graph_data_type())
            for pin in self.input_pins
        ]
        node.outputs = [
            Pin(pin.pin_id, pin.name, pin.direction, pin.graph_data_type())
            for pin in self.output_pins
        ]
        node.metadata[NODE_METADATA_KEY] = {
            TYPE_ID_KEY: self.type_id,
            DEFINITION_VERSION_KEY: self.version,
            CONFIG_KEY: config,
        }
        return node

    def validate_config(self, config: dict[str, Any]) -> list[str]:
        if not isinstance(config, dict):
            return ["Node config must be an object"]
        errors: list[str] = []
        missing = self.required_config_keys - set(config)
        unknown = set(config) - self.allowed_config_keys
        if missing:
            errors.append(f"Missing required config keys: {sorted(missing)}")
        if unknown:
            errors.append(f"Unknown config keys: {sorted(unknown)}")
        try:
            json.dumps(config, ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError):
            errors.append("Node config must contain only JSON values")
        return errors

    def validate_instance(self, node: Node) -> list[str]:
        errors: list[str] = []
        metadata = node.metadata.get(NODE_METADATA_KEY)
        if not isinstance(metadata, dict):
            return ["Node has no SH-SB Node Definition metadata"]
        try:
            type_id = metadata[TYPE_ID_KEY]
            version = metadata[DEFINITION_VERSION_KEY]
            config = metadata.get(CONFIG_KEY, {})
        except KeyError:
            return ["Node Definition identity is incomplete"]
        if type_id != self.type_id or version != self.version:
            return ["Node Definition identity/version does not match registry"]
        errors.extend(self.validate_config(config))
        for label, actual, expected in (
            ("input", node.inputs, self.input_pins),
            ("output", node.outputs, self.output_pins),
        ):
            actual_by_id = {pin.id: pin for pin in actual}
            expected_by_id = {pin.pin_id: pin for pin in expected}
            if set(actual_by_id) != set(expected_by_id):
                errors.append(f"Node {label} pin ids do not match definition")
                continue
            for pin_id, expected_pin in expected_by_id.items():
                pin = actual_by_id[pin_id]
                if pin.name != expected_pin.name:
                    errors.append(f"Node pin {pin_id} name does not match definition")
                if pin.direction is not expected_pin.direction:
                    errors.append(f"Node pin {pin_id} direction does not match definition")
                if pin.data_type != expected_pin.graph_data_type():
                    errors.append(
                        f"Node pin {pin_id} family/type metadata does not match definition"
                    )
        return errors

    def to_dict(self) -> dict[str, object]:
        return {
            "definition_schema_version": 1,
            "type_id": self.type_id,
            "version": self.version,
            "display_name": self.display_name,
            "category": self.category,
            "description": self.description,
            "semantics": self.semantics.value,
            "input_pins": [pin.to_dict() for pin in self.input_pins],
            "output_pins": [pin.to_dict() for pin in self.output_pins],
            "lowering_key": self.lowering_key,
            "required_config_keys": sorted(self.required_config_keys),
            "allowed_config_keys": sorted(self.allowed_config_keys),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> NodeDefinition:
        allowed = {
            "definition_schema_version",
            "type_id",
            "version",
            "display_name",
            "category",
            "description",
            "semantics",
            "input_pins",
            "output_pins",
            "lowering_key",
            "required_config_keys",
            "allowed_config_keys",
        }
        if not isinstance(payload, dict) or set(payload) - allowed:
            raise NodeDefinitionError("Invalid Node Definition fields")
        if payload.get("definition_schema_version") != 1:
            raise NodeDefinitionError(
                f"Unsupported Node Definition schema: {payload.get('definition_schema_version')!r}"
            )
        try:
            return cls(
                type_id=str(payload["type_id"]),
                version=int(payload["version"]),
                display_name=str(payload["display_name"]),
                category=str(payload["category"]),
                description=str(payload.get("description", "")),
                semantics=NodeSemantics(str(payload["semantics"])),
                input_pins=tuple(PinDefinition.from_dict(x) for x in payload.get("input_pins", [])),
                output_pins=tuple(
                    PinDefinition.from_dict(x) for x in payload.get("output_pins", [])
                ),
                lowering_key=(
                    str(payload["lowering_key"])
                    if payload.get("lowering_key") is not None
                    else None
                ),
                required_config_keys=frozenset(
                    str(x) for x in payload.get("required_config_keys", [])
                ),
                allowed_config_keys=frozenset(
                    str(x) for x in payload.get("allowed_config_keys", [])
                ),
            )
        except (KeyError, TypeError, ValueError) as error:
            raise NodeDefinitionError(f"Invalid Node Definition: {error}") from error
