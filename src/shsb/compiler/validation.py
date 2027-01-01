"""Semantic validation for executable Graph documents."""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass

from shsb.core.graph import Graph
from shsb.ir.diagnostics import Diagnostic, DiagnosticCode, Severity
from shsb.nodes.definitions import NodeDefinition, NodeDefinitionError, NodeSemantics
from shsb.nodes.registry import NodeRegistry


@dataclass(frozen=True, slots=True)
class ValidationResult:
    diagnostics: tuple[Diagnostic, ...]

    @property
    def errors(self) -> tuple[Diagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity is Severity.ERROR)

    @property
    def warnings(self) -> tuple[Diagnostic, ...]:
        return tuple(item for item in self.diagnostics if item.severity is Severity.WARNING)

    @property
    def is_valid(self) -> bool:
        return not self.errors


class GraphSemanticValidator:
    """Validate Graph structure, Node contracts, flow and data dependencies.

    Phase 4.1 deliberately supports a linear execution path. Branches and loops
    require structured Node Definitions and will be added in later milestones.
    """

    def __init__(self, registry: NodeRegistry) -> None:
        self.registry = registry

    def validate(self, graph: Graph) -> ValidationResult:
        diagnostics: list[Diagnostic] = []
        definitions: dict[str, NodeDefinition] = {}

        for message in graph.validate():
            diagnostics.append(
                Diagnostic(
                    DiagnosticCode.GRAPH_INVALID,
                    Severity.ERROR,
                    message,
                    remediation="Repair the Graph structure before compilation.",
                )
            )

        for node in graph.nodes.values():
            try:
                definition = self.registry.resolve_node(node)
            except NodeDefinitionError as error:
                metadata = node.metadata.get("shsb")
                if not isinstance(metadata, dict):
                    code = DiagnosticCode.NODE_TYPE_MISSING
                elif "Unsupported Node Definition version" in str(error):
                    code = DiagnosticCode.NODE_DEFINITION_VERSION_UNSUPPORTED
                else:
                    code = DiagnosticCode.NODE_DEFINITION_UNKNOWN
                diagnostics.append(
                    Diagnostic(
                        code,
                        Severity.ERROR,
                        str(error),
                        node_id=node.id,
                        remediation="Register a compatible Node Definition or migrate this Node.",
                    )
                )
                continue

            definitions[node.id] = definition
            for issue in definition.validate_instance(node):
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.NODE_PIN_CONTRACT_MISMATCH
                        if "pin" in issue.lower()
                        else DiagnosticCode.NODE_CONFIG_INVALID,
                        Severity.ERROR,
                        issue,
                        node_id=node.id,
                        remediation="Restore the pins/configuration required by this Node Definition.",
                    )
                )

        incoming: dict[tuple[str, str], list[str]] = defaultdict(list)
        outgoing: dict[tuple[str, str], list[str]] = defaultdict(list)
        exec_adjacency: dict[str, list[str]] = defaultdict(list)
        data_adjacency: dict[str, list[str]] = defaultdict(list)
        exec_edges: list[tuple[str, str, str]] = []
        data_edges: list[tuple[str, str, str]] = []

        for edge in graph.connections.values():
            incoming[(edge.target_node_id, edge.target_pin_id)].append(edge.id)
            outgoing[(edge.source_node_id, edge.source_pin_id)].append(edge.id)
            source = graph.nodes.get(edge.source_node_id)
            target = graph.nodes.get(edge.target_node_id)
            if source is None or target is None:
                continue
            try:
                source_pin = source.pin(edge.source_pin_id)
                target.pin(edge.target_pin_id)
            except ValueError:
                continue
            if source_pin.data_type == "exec":
                exec_adjacency[source.id].append(target.id)
                exec_edges.append((source.id, target.id, edge.id))
            else:
                data_adjacency[source.id].append(target.id)
                data_edges.append((source.id, target.id, edge.id))

        for node in graph.nodes.values():
            definition = definitions.get(node.id)
            if definition is None:
                continue
            for pin in definition.input_pins:
                edge_ids = incoming[(node.id, pin.pin_id)]
                if len(edge_ids) > 1:
                    code = (
                        DiagnosticCode.EXECUTION_FAN_IN
                        if pin.family.value == "execution"
                        else DiagnosticCode.DATA_FAN_IN
                    )
                    diagnostics.append(
                        Diagnostic(
                            code,
                            Severity.ERROR,
                            f"Input pin {pin.name!r} has multiple incoming connections.",
                            node_id=node.id,
                            pin_id=pin.pin_id,
                            edge_id=edge_ids[-1],
                            remediation="Use an explicit Sequence/aggregate construct; MVP inputs accept one source.",
                        )
                    )
                if pin.required and not edge_ids:
                    diagnostics.append(
                        Diagnostic(
                            DiagnosticCode.REQUIRED_INPUT_UNCONNECTED,
                            Severity.ERROR,
                            f"Required input {pin.name!r} is not connected.",
                            node_id=node.id,
                            pin_id=pin.pin_id,
                            remediation="Connect a value source to this input.",
                        )
                    )

            for pin in definition.output_pins:
                edge_ids = outgoing[(node.id, pin.pin_id)]
                if pin.family.value == "execution" and len(edge_ids) > 1:
                    diagnostics.append(
                        Diagnostic(
                            DiagnosticCode.EXECUTION_FAN_OUT,
                            Severity.ERROR,
                            f"Execution output {pin.name!r} branches to multiple targets; branching is not supported in P4.1.",
                            node_id=node.id,
                            pin_id=pin.pin_id,
                            edge_id=edge_ids[-1],
                            remediation="Use a future structured Branch/Sequence Node; do not rely on implicit fan-out.",
                        )
                    )

        entries = [
            node_id
            for node_id, definition in definitions.items()
            if definition.semantics is NodeSemantics.ENTRY
        ]
        terminators = [
            node_id
            for node_id, definition in definitions.items()
            if definition.semantics is NodeSemantics.TERMINATOR
        ]
        if len(entries) != 1:
            diagnostics.append(
                Diagnostic(
                    DiagnosticCode.ENTRY_POINT_COUNT,
                    Severity.ERROR,
                    f"Executable Graph requires exactly one Start Node; found {len(entries)}.",
                    related_node_ids=tuple(sorted(entries)),
                    remediation="Add one Start Node and remove additional entry points.",
                )
            )
        if not terminators:
            diagnostics.append(
                Diagnostic(
                    DiagnosticCode.TERMINATOR_MISSING,
                    Severity.ERROR,
                    "Executable Graph requires at least one End Node.",
                    remediation="Connect the main execution path to an End Node.",
                )
            )

        self._detect_cycles(exec_edges, DiagnosticCode.EXECUTION_CYCLE, diagnostics)
        self._detect_cycles(data_edges, DiagnosticCode.DATA_CYCLE, diagnostics)

        if len(entries) == 1:
            reachable = self._reachable(entries[0], exec_adjacency)
            for node_id, definition in definitions.items():
                if (
                    definition.semantics
                    in {
                        NodeSemantics.EFFECT,
                        NodeSemantics.TERMINATOR,
                        NodeSemantics.CONTROL_FLOW,
                    }
                    and node_id not in reachable
                ):
                    diagnostics.append(
                        Diagnostic(
                            DiagnosticCode.NODE_UNREACHABLE,
                            Severity.ERROR,
                            f"{definition.display_name} Node is not reachable from Start.",
                            node_id=node_id,
                            remediation="Connect this Node to the main execution path or remove it.",
                        )
                    )
            if terminators and not any(node_id in reachable for node_id in terminators):
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.TERMINATOR_MISSING,
                        Severity.ERROR,
                        "No End Node is reachable from Start.",
                        related_node_ids=tuple(sorted(terminators)),
                        remediation="Connect the execution path from Start to End.",
                    )
                )

        used_data_nodes = {source for source, _, _ in data_edges}
        for node_id, definition in definitions.items():
            if (
                definition.semantics is NodeSemantics.PURE_EXPRESSION
                and node_id not in used_data_nodes
            ):
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.PURE_NODE_UNUSED,
                        Severity.WARNING,
                        f"Unused pure Node: {definition.display_name}.",
                        node_id=node_id,
                        remediation="Connect its output to a data input or remove it.",
                    )
                )

        ordered = tuple(sorted(set(diagnostics), key=Diagnostic.sort_key))
        return ValidationResult(ordered)

    @staticmethod
    def _reachable(start: str, adjacency: dict[str, list[str]]) -> set[str]:
        visited: set[str] = set()
        pending = deque([start])
        while pending:
            current = pending.popleft()
            if current in visited:
                continue
            visited.add(current)
            pending.extend(adjacency.get(current, []))
        return visited

    @staticmethod
    def _detect_cycles(
        edges: list[tuple[str, str, str]],
        code: DiagnosticCode,
        diagnostics: list[Diagnostic],
    ) -> None:
        adjacency: dict[str, list[tuple[str, str]]] = defaultdict(list)
        for source, target, edge_id in edges:
            adjacency[source].append((target, edge_id))

        state: dict[str, int] = {}
        stack: list[str] = []
        reported: set[str] = set()

        def visit(node_id: str) -> None:
            state[node_id] = 1
            stack.append(node_id)
            for target, edge_id in adjacency.get(node_id, []):
                if state.get(target, 0) == 0:
                    visit(target)
                elif state.get(target) == 1 and edge_id not in reported:
                    cycle_start = stack.index(target)
                    related = tuple(stack[cycle_start:] + [target])
                    diagnostics.append(
                        Diagnostic(
                            code,
                            Severity.ERROR,
                            "Cycle detected in execution flow."
                            if code is DiagnosticCode.EXECUTION_CYCLE
                            else "Cycle detected in data dependencies.",
                            node_id=node_id,
                            edge_id=edge_id,
                            related_node_ids=related,
                            remediation=(
                                "Represent repetition with an explicit Loop Node."
                                if code is DiagnosticCode.EXECUTION_CYCLE
                                else "Remove the cyclic data dependency."
                            ),
                        )
                    )
                    reported.add(edge_id)
            stack.pop()
            state[node_id] = 2

        for node_id in sorted(set(adjacency) | {target for _, target, _ in edges}):
            if state.get(node_id, 0) == 0:
                visit(node_id)
