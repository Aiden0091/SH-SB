"""Small built-in Node set for the Phase 4.1 Graph-to-IR vertical slice."""

from __future__ import annotations

from shsb.core.graph import PinDirection
from shsb.ir.types import ANY, STR
from shsb.nodes.definitions import (
    NodeDefinition,
    NodeSemantics,
    PinDefinition,
    PinFamily,
)
from shsb.nodes.registry import NodeRegistry


def create_builtin_registry() -> NodeRegistry:
    execution_input = lambda pin_id, name: PinDefinition(
        pin_id, name, PinDirection.INPUT, PinFamily.EXECUTION
    )
    execution_output = lambda pin_id, name: PinDefinition(
        pin_id, name, PinDirection.OUTPUT, PinFamily.EXECUTION
    )
    data_input = lambda pin_id, name, required=True: PinDefinition(
        pin_id, name, PinDirection.INPUT, PinFamily.DATA, ANY, required=required
    )
    data_output = lambda pin_id, name, descriptor=ANY: PinDefinition(
        pin_id, name, PinDirection.OUTPUT, PinFamily.DATA, descriptor
    )

    definitions = [
        NodeDefinition(
            type_id="shsb.flow.start",
            version=1,
            display_name="Start",
            category="Flow",
            description="Entry point of a Blueprint module.",
            semantics=NodeSemantics.ENTRY,
            output_pins=(execution_output("exec_out", "Exec Out"),),
            lowering_key="start",
        ),
        NodeDefinition(
            type_id="shsb.io.print",
            version=1,
            display_name="Print",
            category="Input/Output",
            description="Write a value to standard output.",
            semantics=NodeSemantics.EFFECT,
            input_pins=(
                execution_input("exec_in", "Exec In"),
                data_input("value", "Value"),
            ),
            output_pins=(execution_output("exec_out", "Exec Out"),),
            lowering_key="print",
        ),
        NodeDefinition(
            type_id="shsb.value.literal",
            version=1,
            display_name="Literal",
            category="Values",
            description="A JSON-compatible literal value.",
            semantics=NodeSemantics.PURE_EXPRESSION,
            output_pins=(data_output("value", "Value"),),
            lowering_key="literal",
            required_config_keys=frozenset({"value"}),
            allowed_config_keys=frozenset({"value"}),
        ),
        NodeDefinition(
            type_id="shsb.flow.end",
            version=1,
            display_name="End",
            category="Flow",
            description="Explicit end of a Blueprint execution path.",
            semantics=NodeSemantics.TERMINATOR,
            input_pins=(execution_input("exec_in", "Exec In"),),
            lowering_key="end",
        ),
    ]
    return NodeRegistry(definitions)
