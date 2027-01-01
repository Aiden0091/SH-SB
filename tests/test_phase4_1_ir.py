import json

import pytest

from shsb.compiler.lowering import GraphToIRLowerer
from shsb.compiler.validation import GraphSemanticValidator
from shsb.ir.diagnostics import DiagnosticCode
from shsb.ir.model import IRBlock, IRLiteral, IRModule, IRPrint, SourceOrigin
from shsb.ir.serializer import IRSerializationError, IRSerializer
from shsb.ir.types import ANY
from shsb.ir.validator import IRValidator
from shsb.nodes.builtins import create_builtin_registry
from tests.test_phase4_1_semantics import build_linear_graph


def test_graph_to_ir_lowers_ordered_print_sequence_deterministically():
    graph, registry, *_ = build_linear_graph("first", 2, {"ok": True})
    lowerer = GraphToIRLowerer(registry)

    first = lowerer.lower(graph)
    second = lowerer.lower(graph)

    assert first.succeeded
    assert first.module is not None
    assert first.module == second.module
    assert [statement.value.value for statement in first.module.body.statements] == [
        "first",
        2,
        {"ok": True},
    ]
    assert [statement.origin.node_id for statement in first.module.body.statements]


def test_ir_json_round_trip_and_serialization_are_deterministic():
    graph, registry, *_ = build_linear_graph("stable")
    module = GraphToIRLowerer(registry).lower(graph).module
    serializer = IRSerializer()

    first_json = serializer.dumps(module)
    second_json = serializer.dumps(module)
    restored = serializer.loads(first_json)

    assert first_json == second_json
    assert restored == module


def test_ir_serializer_rejects_unsupported_version():
    graph, registry, *_ = build_linear_graph("x")
    payload = GraphToIRLowerer(registry).lower(graph).module.to_dict()
    payload["ir_version"] = 999

    with pytest.raises(IRSerializationError, match="Unsupported IR version"):
        IRSerializer().loads(json.dumps(payload))


def test_ir_validator_rejects_wrong_graph_origin():
    graph, registry, *_ = build_linear_graph("x")
    module = GraphToIRLowerer(registry).lower(graph).module
    statement = module.body.statements[0]
    wrong_literal = IRLiteral(
        ir_id=statement.value.ir_id,
        origin=SourceOrigin("different-graph", statement.value.origin.node_id, "value"),
        value="x",
        annotation=ANY,
    )
    wrong_statement = IRPrint(statement.ir_id, statement.origin, wrong_literal)
    bad_module = IRModule(
        module.module_id,
        module.graph_fingerprint,
        module.ir_version,
        IRBlock(module.body.block_id, (wrong_statement,)),
    )

    result = IRValidator().validate(bad_module)

    assert any(item.code == DiagnosticCode.IR_INVALID for item in result)


def test_ir_serializer_rejects_non_json_literal_values():
    graph, registry, *_ = build_linear_graph("x")
    module = GraphToIRLowerer(registry).lower(graph).module
    statement = module.body.statements[0]
    invalid_literal = IRLiteral(
        statement.value.ir_id,
        statement.value.origin,
        object(),
        ANY,
    )
    bad_module = IRModule(
        module.module_id,
        module.graph_fingerprint,
        module.ir_version,
        IRBlock(module.body.block_id, (IRPrint(statement.ir_id, statement.origin, invalid_literal),)),
    )

    with pytest.raises(IRSerializationError, match="Cannot serialize invalid IR"):
        IRSerializer().dumps(bad_module)


def test_lowerer_returns_node_linked_diagnostics_for_unsupported_graph_nodes():
    registry = create_builtin_registry()
    graph = __import__("shsb.core.graph", fromlist=["Graph"]).Graph()
    start = registry.resolve("shsb.flow.start").instantiate()
    end = registry.resolve("shsb.flow.end").instantiate()
    unknown = registry.resolve("shsb.io.print").instantiate()
    graph.add_node(start)
    graph.add_node(end)
    graph.add_node(unknown)
    from shsb.core.graph import Connection
    graph.add_connection(Connection.create((start.id, "exec_out"), (unknown.id, "exec_in")))
    graph.add_connection(Connection.create((unknown.id, "exec_out"), (end.id, "exec_in")))

    result = GraphToIRLowerer(registry).lower(graph)

    assert result.module is None
    assert any(item.code == DiagnosticCode.REQUIRED_INPUT_UNCONNECTED for item in result.diagnostics)
    assert any(item.node_id == unknown.id for item in result.diagnostics)
