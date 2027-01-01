"""Structural validation for serialized intermediate representation."""

from __future__ import annotations

import json
import keyword
from collections.abc import Iterable

from shsb.ir.diagnostics import Diagnostic, DiagnosticCode, Severity
from shsb.ir.model import IR_VERSION, IRFunction, IRLiteral, IRModule, IRPrint


def _json_value(value: object) -> bool:
    try:
        json.dumps(value, ensure_ascii=False, allow_nan=False)
        return True
    except (TypeError, ValueError):
        return False


def _valid_identifier(value: str) -> bool:
    return value.isidentifier() and not keyword.iskeyword(value)


class IRValidator:
    def validate(self, module: IRModule) -> tuple[Diagnostic, ...]:
        diagnostics: list[Diagnostic] = []
        if module.ir_version != IR_VERSION:
            diagnostics.append(
                Diagnostic(
                    DiagnosticCode.IR_VERSION_UNSUPPORTED,
                    Severity.ERROR,
                    f"Unsupported IR version: {module.ir_version}",
                )
            )
            return tuple(diagnostics)

        if not module.module_id.strip() or not module.graph_fingerprint.strip():
            diagnostics.append(
                Diagnostic(
                    DiagnosticCode.IR_INVALID,
                    Severity.ERROR,
                    "IR module id and graph fingerprint are required.",
                )
            )

        ir_ids: set[str] = set()

        def add_id(ir_id: str, node_id: str | None = None) -> None:
            if not ir_id.strip():
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.IR_INVALID,
                        Severity.ERROR,
                        "IR element id cannot be empty.",
                        node_id=node_id,
                    )
                )
            elif ir_id in ir_ids:
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.IR_INVALID,
                        Severity.ERROR,
                        f"Duplicate IR element id: {ir_id}",
                        node_id=node_id,
                    )
                )
            else:
                ir_ids.add(ir_id)

        def validate_origin(origin, node_id: str | None = None) -> None:
            if origin.graph_fingerprint != module.graph_fingerprint:
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.IR_INVALID,
                        Severity.ERROR,
                        "Source origin belongs to a different Graph fingerprint.",
                        node_id=node_id or origin.node_id,
                    )
                )
            if not origin.node_id.strip():
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.IR_INVALID,
                        Severity.ERROR,
                        "Source origin must identify a source Node.",
                        node_id=node_id,
                    )
                )

        def validate_literal(literal: IRLiteral) -> None:
            add_id(literal.ir_id, literal.origin.node_id)
            validate_origin(literal.origin, literal.origin.node_id)
            if not _json_value(literal.value):
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.IR_INVALID,
                        Severity.ERROR,
                        "IR v1 literal value must be JSON serializable.",
                        node_id=literal.origin.node_id,
                    )
                )

        def validate_print(statement: IRPrint) -> None:
            add_id(statement.ir_id, statement.origin.node_id)
            validate_origin(statement.origin, statement.origin.node_id)
            validate_literal(statement.value)

        def validate_function(function: IRFunction) -> None:
            add_id(function.function_id)
            if not _valid_identifier(function.name):
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.IR_INVALID,
                        Severity.ERROR,
                        f"Invalid Python function identifier: {function.name!r}",
                    )
                )
            parameter_names: set[str] = set()
            for parameter in function.parameters:
                add_id(parameter.symbol_id)
                if not _valid_identifier(parameter.name) or parameter.name in parameter_names:
                    diagnostics.append(
                        Diagnostic(
                            DiagnosticCode.IR_INVALID,
                            Severity.ERROR,
                            f"Invalid or duplicate parameter name: {parameter.name!r}",
                        )
                    )
                parameter_names.add(parameter.name)
                if not _json_value(parameter.default_value):
                    diagnostics.append(
                        Diagnostic(
                            DiagnosticCode.IR_INVALID,
                            Severity.ERROR,
                            f"Default value for parameter {parameter.name!r} is not JSON serializable.",
                        )
                    )
            validate_block(function.body)

        def validate_block(block) -> None:
            add_id(block.block_id)
            for statement in block.statements:
                if isinstance(statement, IRPrint):
                    validate_print(statement)
                else:
                    diagnostics.append(
                        Diagnostic(
                            DiagnosticCode.IR_INVALID,
                            Severity.ERROR,
                            f"Unsupported IR statement object: {type(statement).__name__}",
                        )
                    )

        validate_block(module.body)
        for function in module.functions:
            validate_function(function)

        symbol_ids: set[str] = set()
        for symbol in module.symbols:
            add_id(symbol.symbol_id, symbol.origin_node_id)
            if symbol.symbol_id in symbol_ids:
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.IR_INVALID,
                        Severity.ERROR,
                        f"Duplicate symbol id: {symbol.symbol_id}",
                        node_id=symbol.origin_node_id,
                    )
                )
            symbol_ids.add(symbol.symbol_id)
            if not _valid_identifier(symbol.name):
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.IR_INVALID,
                        Severity.ERROR,
                        f"Invalid Python symbol name: {symbol.name!r}",
                        node_id=symbol.origin_node_id,
                    )
                )
            if not symbol.scope_id.strip():
                diagnostics.append(
                    Diagnostic(
                        DiagnosticCode.IR_INVALID,
                        Severity.ERROR,
                        f"Symbol {symbol.name!r} has no lexical scope.",
                        node_id=symbol.origin_node_id,
                    )
                )

        return tuple(sorted(diagnostics, key=Diagnostic.sort_key))
