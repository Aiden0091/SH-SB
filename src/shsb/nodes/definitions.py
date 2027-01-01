"""Versioned Node Definition contract. Definitions contain metadata, never serialized code."""

from __future__ import annotations

import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from shsb.core.graph import Node, Pin, PinDirection
from shsb.ir.types import ANY, TypeDescriptor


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
