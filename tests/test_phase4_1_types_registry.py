import pytest

from shsb.core.graph import PinDirection
from shsb.ir.types import INT, STR, TypeDescriptor
from shsb.nodes.builtins import create_builtin_registry
from shsb.nodes.definitions import NodeDefinitionError
from shsb.nodes.registry import NodeRegistry


def test_nested_type_descriptor_round_trip_is_structured_and_safe():
    descriptor = TypeDescriptor.generic(
        "dict",
        STR,
        TypeDescriptor.generic("list", TypeDescriptor.union(INT, TypeDescriptor.none())),
    )

    restored = TypeDescriptor.from_dict(descriptor.to_dict())

    assert restored == descriptor
    assert restored.display_name() == "dict[str, list[int | None]]"
    assert restored.to_graph_annotation() == "dict[str, list[int | None]]"


def test_union_flattens_nested_members_and_collapses_single_member():
    nested = TypeDescriptor.union(INT, TypeDescriptor.union(STR, INT))

    assert nested == TypeDescriptor.union(INT, STR)
    assert TypeDescriptor.union(INT) == INT


def test_type_descriptor_rejects_malformed_payloads():
    with pytest.raises(ValueError, match="requires a non-empty name"):
        TypeDescriptor.from_dict({"kind": "atom"})
    with pytest.raises(ValueError, match="Unknown type descriptor fields"):
        TypeDescriptor.from_dict({"kind": "any", "python": "exec('bad')"})


def test_builtin_registry_registers_stable_versioned_definitions():
    registry = create_builtin_registry()

    assert len(registry) == 4
    assert [item.type_id for item in registry.definitions()] == [
        "shsb.flow.end",
        "shsb.flow.start",
        "shsb.io.print",
        "shsb.value.literal",
    ]
    assert registry.resolve("shsb.io.print", 1).display_name == "Print"


def test_node_definition_and_registry_round_trip_without_serializing_handlers():
    registry = create_builtin_registry()

    payload = registry.to_dict()
    restored = NodeRegistry.from_dict(payload)

    assert restored.to_dict() == payload
    assert restored.resolve("shsb.io.print", 1).lowering_key == "print"
    assert "handler" not in str(payload).lower()


def test_node_registry_rejects_unknown_schema_version():
    registry = create_builtin_registry()
    payload = registry.to_dict()
    payload["registry_schema_version"] = 999

    with pytest.raises(NodeDefinitionError, match="Unsupported Node Registry schema"):
        NodeRegistry.from_dict(payload)


def test_registry_rejects_duplicate_and_unsupported_versions():
    registry = create_builtin_registry()
    definition = registry.resolve("shsb.flow.start")

    with pytest.raises(NodeDefinitionError, match="already registered"):
        registry.register(definition)
    with pytest.raises(NodeDefinitionError, match="Unsupported Node Definition version"):
        registry.resolve("shsb.flow.start", 99)


def test_node_factory_persists_definition_identity_and_pin_contract():
    registry = create_builtin_registry()
    definition = registry.resolve("shsb.io.print")
    node = definition.instantiate()

    assert [(pin.id, pin.direction, pin.data_type) for pin in node.inputs] == [
        ("exec_in", PinDirection.INPUT, "exec"),
        ("value", PinDirection.INPUT, "any"),
    ]
    assert node.metadata["shsb"] == {
        "type_id": "shsb.io.print",
        "definition_version": 1,
        "config": {},
    }
    assert definition.validate_instance(node) == []


def test_effect_and_terminator_require_execution_inputs():
    registry = create_builtin_registry()

    print_definition = registry.resolve("shsb.io.print")
    end_definition = registry.resolve("shsb.flow.end")

    assert print_definition.input_pins[0].required is True
    assert end_definition.input_pins[0].required is True


def test_literal_node_requires_json_value_config():
    registry = create_builtin_registry()
    literal = registry.resolve("shsb.value.literal")

    with pytest.raises(NodeDefinitionError, match="Missing required config keys"):
        literal.instantiate()
    with pytest.raises(NodeDefinitionError, match="JSON values"):
        literal.instantiate(config={"value": object()})

    node = literal.instantiate(config={"value": [1, "two", None, True]})
    assert registry.config_for(node) == {"value": [1, "two", None, True]}


def test_node_definition_detects_modified_pin_schema():
    registry = create_builtin_registry()
    definition = registry.resolve("shsb.flow.start")
    node = definition.instantiate()
    node.outputs[0].id = "renamed-output"

    assert any("pin ids do not match" in item for item in definition.validate_instance(node))
