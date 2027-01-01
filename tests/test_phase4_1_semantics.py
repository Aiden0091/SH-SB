from shsb.core.graph import Connection, Graph, Node
from shsb.compiler.validation import GraphSemanticValidator
from shsb.ir.diagnostics import DiagnosticCode, Severity
from shsb.nodes.builtins import create_builtin_registry


def build_linear_graph(*values):
    registry = create_builtin_registry()
    definitions = {
        item.type_id: item for item in registry.definitions()
    }
    graph = Graph()
    start = definitions["shsb.flow.start"].instantiate()
    end = definitions["shsb.flow.end"].instantiate()
    graph.add_node(start)
    graph.add_node(end)

    print_nodes = []
    literal_nodes = []
    previous_exec = (start.id, "exec_out")
    for value in values:
        literal = definitions["shsb.value.literal"].instantiate(config={"value": value})
        printer = definitions["shsb.io.print"].instantiate()
        graph.add_node(literal)
        graph.add_node(printer)
        graph.add_connection(Connection.create((literal.id, "value"), (printer.id, "value")))
        graph.add_connection(Connection.create(previous_exec, (printer.id, "exec_in")))
        previous_exec = (printer.id, "exec_out")
        print_nodes.append(printer)
        literal_nodes.append(literal)

    graph.add_connection(Connection.create(previous_exec, (end.id, "exec_in")))
    return graph, registry, start, print_nodes, literal_nodes, end


def test_semantic_validator_accepts_linear_start_print_end_graph():
    graph, registry, *_ = build_linear_graph("hello", 42)

    result = GraphSemanticValidator(registry).validate(graph)

    assert result.is_valid
    assert result.errors == []
    assert result.warnings == []


def test_semantic_validator_requires_one_entry_and_reachable_end():
    registry = create_builtin_registry()
    literal = registry.resolve("shsb.value.literal").instantiate(config={"value": "unused"})
    graph = Graph()
    graph.add_node(literal)

    result = GraphSemanticValidator(registry).validate(graph)
    codes = {item.code for item in result.errors}

    assert DiagnosticCode.ENTRY_POINT_COUNT in codes
    assert DiagnosticCode.TERMINATOR_MISSING in codes
    assert DiagnosticCode.PURE_NODE_UNUSED in {item.code for item in result.warnings}


def test_semantic_validator_reports_nodes_without_definition_identity():
    registry = create_builtin_registry()
    graph = Graph()
    node = Node.create("Unregistered")
    graph.add_node(node)

    result = GraphSemanticValidator(registry).validate(graph)

    assert any(
        item.code == DiagnosticCode.NODE_TYPE_MISSING and item.node_id == node.id
        for item in result.errors
    )


def test_semantic_validator_rejects_unconnected_required_data_input():
    graph, registry, _, print_nodes, _, _ = build_linear_graph()
    printer = print_nodes[0]
    printer.inputs = [pin for pin in printer.inputs if pin.id != "value"]

    result = GraphSemanticValidator(registry).validate(graph)

    assert any(
        item.code == DiagnosticCode.NODE_PIN_CONTRACT_MISMATCH
        and item.node_id == printer.id
        for item in result.errors
    )


def test_semantic_validator_rejects_multiple_data_sources_for_one_input():
    graph, registry, _, print_nodes, literals, _ = build_linear_graph("first")
    second = registry.resolve("shsb.value.literal").instantiate(config={"value": "second"})
    graph.add_node(second)
    graph.add_connection(Connection.create((second.id, "value"), (print_nodes[0].id, "value")))

    result = GraphSemanticValidator(registry).validate(graph)

    assert any(
        item.code == DiagnosticCode.DATA_FAN_IN
        and item.node_id == print_nodes[0].id
        and item.pin_id == "value"
        for item in result.errors
    )


def test_semantic_validator_rejects_execution_fan_out():
    graph, registry, start, _, _, _ = build_linear_graph("one")
    extra_print = registry.resolve("shsb.io.print").instantiate()
    extra_literal = registry.resolve("shsb.value.literal").instantiate(config={"value": "two"})
    graph.add_node(extra_print)
    graph.add_node(extra_literal)
    graph.add_connection(Connection.create((extra_literal.id, "value"), (extra_print.id, "value")))
    graph.add_connection(Connection.create((start.id, "exec_out"), (extra_print.id, "exec_in")))

    result = GraphSemanticValidator(registry).validate(graph)

    assert any(item.code == DiagnosticCode.EXECUTION_FAN_OUT for item in result.errors)


def test_semantic_validator_detects_execution_cycle():
    graph, registry, start, print_nodes, _, end = build_linear_graph("a", "b")
    graph.add_connection(
        Connection.create((print_nodes[1].id, "exec_out"), (print_nodes[0].id, "exec_in"))
    )

    result = GraphSemanticValidator(registry).validate(graph)

    assert any(
        item.code == DiagnosticCode.EXECUTION_CYCLE
        and item.severity is Severity.ERROR
        for item in result.errors
    )


def test_semantic_validator_rejects_execution_data_family_mismatch():
    graph, registry, start, print_nodes, _, _ = build_linear_graph("hello")
    edge = next(
        edge for edge in graph.connections.values()
        if edge.target_node_id == print_nodes[0].id and edge.target_pin_id == "value"
    )
    edge.source_pin_id = "exec_out"

    result = GraphSemanticValidator(registry).validate(graph)

    assert any(item.code == DiagnosticCode.GRAPH_INVALID for item in result.errors)
