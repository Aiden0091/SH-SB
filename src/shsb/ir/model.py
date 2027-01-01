"""Immutable, versioned and Qt-independent intermediate representation."""

from __future__ import annotations  # noqa: I001

from dataclasses import dataclass

from .types import TypeDescriptor


IR_VERSION = 1


@dataclass(frozen=True, slots=True)
class SourceOrigin:
    graph_fingerprint: str
    node_id: str
    pin_id: str | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "graph_fingerprint": self.graph_fingerprint,
            "node_id": self.node_id,
            "pin_id": self.pin_id,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> SourceOrigin:
        return cls(
            graph_fingerprint=str(payload["graph_fingerprint"]),
            node_id=str(payload["node_id"]),
            pin_id=str(payload["pin_id"]) if payload.get("pin_id") is not None else None,
        )


@dataclass(frozen=True, slots=True)
class IRSymbol:
    symbol_id: str
    name: str
    kind: str
    scope_id: str
    origin_node_id: str
    annotation: TypeDescriptor

    def to_dict(self) -> dict[str, object]:
        return {
            "symbol_id": self.symbol_id,
            "name": self.name,
            "kind": self.kind,
            "scope_id": self.scope_id,
            "origin_node_id": self.origin_node_id,
            "annotation": self.annotation.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> IRSymbol:
        return cls(
            symbol_id=str(payload["symbol_id"]),
            name=str(payload["name"]),
            kind=str(payload["kind"]),
            scope_id=str(payload["scope_id"]),
            origin_node_id=str(payload["origin_node_id"]),
            annotation=TypeDescriptor.from_dict(payload["annotation"]),
        )


@dataclass(frozen=True, slots=True)
class IRParameter:
    symbol_id: str
    name: str
    annotation: TypeDescriptor = TypeDescriptor.any()
    default_value: object | None = None

    def to_dict(self) -> dict[str, object]:
        return {
            "symbol_id": self.symbol_id,
            "name": self.name,
            "annotation": self.annotation.to_dict(),
            "default_value": self.default_value,
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> IRParameter:
        return cls(
            symbol_id=str(payload["symbol_id"]),
            name=str(payload["name"]),
            annotation=TypeDescriptor.from_dict(payload["annotation"]),
            default_value=payload.get("default_value"),
        )


@dataclass(frozen=True, slots=True)
class IRLiteral:
    ir_id: str
    origin: SourceOrigin
    value: object
    annotation: TypeDescriptor = TypeDescriptor.any()

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": "literal",
            "ir_id": self.ir_id,
            "origin": self.origin.to_dict(),
            "value": self.value,
            "annotation": self.annotation.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> IRLiteral:
        return cls(
            ir_id=str(payload["ir_id"]),
            origin=SourceOrigin.from_dict(payload["origin"]),
            value=payload["value"],
            annotation=TypeDescriptor.from_dict(payload["annotation"]),
        )


@dataclass(frozen=True, slots=True)
class IRPrint:
    ir_id: str
    origin: SourceOrigin
    value: IRLiteral

    def to_dict(self) -> dict[str, object]:
        return {
            "kind": "print",
            "ir_id": self.ir_id,
            "origin": self.origin.to_dict(),
            "value": self.value.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> IRPrint:
        raw_value = payload["value"]
        if not isinstance(raw_value, dict) or raw_value.get("kind") != "literal":
            raise ValueError("IRPrint value must be a literal expression in IR v1")
        return cls(
            ir_id=str(payload["ir_id"]),
            origin=SourceOrigin.from_dict(payload["origin"]),
            value=IRLiteral.from_dict(raw_value),
        )


IRStatement = IRPrint


@dataclass(frozen=True, slots=True)
class IRBlock:
    block_id: str
    statements: tuple[IRStatement, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "block_id": self.block_id,
            "statements": [statement.to_dict() for statement in self.statements],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> IRBlock:
        statements: list[IRStatement] = []
        for raw in payload.get("statements", []):
            if not isinstance(raw, dict):
                raise ValueError("IR statement must be an object")
            kind = raw.get("kind")
            if kind == "print":
                statements.append(IRPrint.from_dict(raw))
            else:
                raise ValueError(f"Unsupported IR statement kind: {kind!r}")
        return cls(block_id=str(payload["block_id"]), statements=tuple(statements))


@dataclass(frozen=True, slots=True)
class IRFunction:
    function_id: str
    name: str
    scope_id: str
    parameters: tuple[IRParameter, ...]
    return_type: TypeDescriptor
    body: IRBlock

    def to_dict(self) -> dict[str, object]:
        return {
            "function_id": self.function_id,
            "name": self.name,
            "scope_id": self.scope_id,
            "parameters": [parameter.to_dict() for parameter in self.parameters],
            "return_type": self.return_type.to_dict(),
            "body": self.body.to_dict(),
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> IRFunction:
        return cls(
            function_id=str(payload["function_id"]),
            name=str(payload["name"]),
            scope_id=str(payload["scope_id"]),
            parameters=tuple(IRParameter.from_dict(x) for x in payload.get("parameters", [])),
            return_type=TypeDescriptor.from_dict(payload["return_type"]),
            body=IRBlock.from_dict(payload["body"]),
        )


@dataclass(frozen=True, slots=True)
class IRModule:
    module_id: str
    graph_fingerprint: str
    ir_version: int
    body: IRBlock
    functions: tuple[IRFunction, ...] = ()
    symbols: tuple[IRSymbol, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "ir_version": self.ir_version,
            "module_id": self.module_id,
            "graph_fingerprint": self.graph_fingerprint,
            "body": self.body.to_dict(),
            "functions": [function.to_dict() for function in self.functions],
            "symbols": [symbol.to_dict() for symbol in self.symbols],
        }

    @classmethod
    def from_dict(cls, payload: dict[str, object]) -> IRModule:
        return cls(
            module_id=str(payload["module_id"]),
            graph_fingerprint=str(payload["graph_fingerprint"]),
            ir_version=int(payload["ir_version"]),
            body=IRBlock.from_dict(payload["body"]),
            functions=tuple(IRFunction.from_dict(x) for x in payload.get("functions", [])),
            symbols=tuple(IRSymbol.from_dict(x) for x in payload.get("symbols", [])),
        )
