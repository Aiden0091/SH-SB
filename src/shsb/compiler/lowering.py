"""Deterministic Graph-to-IR lowering for the Phase 4.1 vertical slice."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from shsb.core.graph import Graph
from shsb.ir.diagnostics import Diagnostic, DiagnosticCode, Severity
from shsb.ir.model import IRBlock, IRLiteral, IRModule, IRPrint, SourceOrigin
from shsb.ir.types import ANY
from shsb.nodes.definitions import NodeDefinitionError, NodeSemantics
from shsb.nodes.registry import NodeRegistry
from shsb.compiler.validation import GraphSemanticValidator, ValidationResult


@dataclass(frozen=True, slots=True)
class LoweringResult:
    module: IRModule | None
    diagnostics: tuple[Diagnostic, ...]

    @property
    def succeeded(self) -> bool:
        return self.module is not None and not any(
            item.severity is Severity.ERROR for item in self.diagnostics
        )


class GraphToIRLowerer:
    """Lower Start -> Print* -> End with connected Literal data sources.

    This deliberately small vertical slice proves the architecture boundary.
    Branch, loops, assignments and functions are introduced in P4.2.
    """

    def __init__(
        self,
        registry: NodeRegistry,
        validator: GraphSemanticValidator | None = None,
    ) -> None:
        self.registry = registry
        self.validator = validator or GraphSemanticValidator(registry)

    def lower(self, graph: Graph) -> LoweringResult:
        validation: ValidationResult = self.validator.validate(graph)
        if not validation.is_valid:
            return LoweringResult(None, validation.diagnostics)

        graph_payload = graph.to_dict()
        canonical = json.dumps(
            graph_payload,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            allow_nan=False,
        ).encode("utf-8")
        fingerprint = hashlib.sha256(canonical).hexdigest()
        module_id = f"module:{fingerprint[:20]}"

        definitions = {
            node_id: self.registry.resolve_node(node)
            for node_id, node in graph.nodes.items()
        }
        start_nodes = [
            node_id
            for node_id, definition in definitions.items()
            if definition.semantics is NodeSemantics.ENTRY
        ]
        start_id = start_nodes[0]

        exec_successor: dict[str, str] = {}
        data_source: dict[tuple[str, str], str] = {}
        for edge in graph.connections.values():
            source = graph.nodes[edge.source_node_id]
            source_pin = source.pin(edge.source_pin_id)
            if source_pin.data_type == "exec":
                exec_successor[source.id] = edge.target_node_id
            else:
                data_source[(edge.target_node_id, edge.target_pin_id)] = edge.source_node_id

        statements: list[IRPrint] = []
        diagnostics = list(validation.diagnostics)
        current = exec_successor.get(start_id)
        visited: set[str] = {start_id}

        while current is not None:
            if current in visited:
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.EXECUTION_CYCLE,
                        Severity.ERROR,
                        "Cycle encountered while lowering execution flow.",
                        node_id=current,
                    )
                )
                return LoweringResult(None, tuple(sorted(diagnostics, key=Diagnostic.sort_key)))
            visited.add(current)
            node = graph.nodes[current]
            definition = definitions[current]

            if definition.semantics is NodeSemantics.TERMINATOR:
                break

            if definition.lowering_key == "print":
                source_id = data_source.get((current, "value"))
                if source_id is None:
                    diagnostics.append(
                        Diagnostic(
                            DiagnosticCode.REQUIRED_INPUT_UNCONNECTED,
                            Severity.ERROR,
                            "Print value is not connected.",
                            node_id=current,
                            pin_id="value",
                        )
                    )
                    return LoweringResult(None, tuple(sorted(diagnostics, key=Diagnostic.sort_key)))
                source_node = graph.nodes[source_id]
                source_definition = definitions[source_id]
                if source_definition.lowering_key != "literal":
                    diagnostics.append(
                        Diagnostic(
                            DiagnosticCode.LOWERING_UNSUPPORTED,
                            Severity.ERROR,
                            "P4.1 Print accepts a Literal data source only.",
                            node_id=current,
                            pin_id="value",
                            related_node_ids=(source_id,),
                            remediation="Connect a Literal Node; other expression kinds are added in P4.2.",
                        )
                    )
                    return LoweringResult(None, tuple(sorted(diagnostics, key=Diagnostic.sort_key)))
                config = self.registry.config_for(source_node)
                expression = IRLiteral(
                    ir_id=f"literal:{current}:value",
                    origin=SourceOrigin(fingerprint, source_id, "value"),
                    value=config["value"],
                    annotation=ANY,
                )
                statements.append(
                    IRPrint(
                        ir_id=f"print:{current}",
                        origin=SourceOrigin(fingerprint, current),
                        value=expression,
                    )
                )
            else:
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.LOWERING_UNSUPPORTED,
                        Severity.ERROR,
                        f"Node {definition.display_name!r} is not supported by the P4.1 lowerer.",
                        node_id=current,
                        remediation="This vertical slice supports Print effects only.",
                    )
                )
                return LoweringResult(None, tuple(sorted(diagnostics, key=Diagnostic.sort_key)))

            current = exec_successor.get(current)

        if current is None:
            diagnostics.append(
                Diagnostic(
                    DiagnosticCode.TERMINATOR_MISSING,
                    Severity.ERROR,
                    "Execution path ended without reaching an End Node.",
                    node_id=visited.pop() if visited else None,
                )
            )
            return LoweringResult(None, tuple(sorted(diagnostics, key=Diagnostic.sort_key)))

        block = IRBlock(
            block_id=f"block:{fingerprint[:20]}:module",
            statements=tuple(statements),
        )
        module = IRModule(
            module_id=module_id,
            graph_fingerprint=fingerprint,
            ir_version=1,
            body=block,
        )
        from shsb.ir.validator import IRValidator

        ir_diagnostics = IRValidator().validate(module)
        diagnostics.extend(ir_diagnostics)
        if any(item.severity is Severity.ERROR for item in diagnostics):
            return LoweringResult(None, tuple(sorted(diagnostics, key=Diagnostic.sort_key)))
        return LoweringResult(module, tuple(sorted(diagnostics, key=Diagnostic.sort_key)))
