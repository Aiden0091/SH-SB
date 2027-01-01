"""Python-like lexical scopes for semantic analysis."""

from __future__ import annotations

import hashlib
import keyword
from dataclasses import dataclass, field
from enum import StrEnum

from shsb.ir.types import ANY, TypeDescriptor


class ScopeKind(StrEnum):
    MODULE = "module"
    FUNCTION = "function"


class SymbolKind(StrEnum):
    VARIABLE = "variable"
    FUNCTION = "function"
    PARAMETER = "parameter"


class SymbolError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Symbol:
    symbol_id: str
    name: str
    kind: SymbolKind
    scope_id: str
    origin_node_id: str
    annotation: TypeDescriptor = ANY


@dataclass(slots=True)
class Scope:
    scope_id: str
    name: str
    kind: ScopeKind
    parent: Scope | None = None
    symbols: dict[str, Symbol] = field(default_factory=dict)
    children: dict[str, Scope] = field(default_factory=dict)


class SymbolTable:
    """Lexical lookup: local scope first, then enclosing scopes.

    Branch and loop regions deliberately do not create a new Python scope.
    Function scopes do; closures can resolve names in their parent scopes.
    """

    def __init__(self, module_name: str = "__main__") -> None:
        self.root = Scope("module", module_name, ScopeKind.MODULE)
        self._scopes = {self.root.scope_id: self.root}

    def create_function_scope(
        self,
        name: str,
        *,
        parent_scope_id: str = "module",
        scope_id: str | None = None,
    ) -> Scope:
        parent = self.get_scope(parent_scope_id)
        if not name.isidentifier() or keyword.iskeyword(name):
            raise SymbolError(f"Invalid Python scope name: {name!r}")
        if name in parent.children:
            raise SymbolError(f"Duplicate child scope: {name}")
        resolved_id = scope_id or f"{parent_scope_id}/function:{name}"
        if resolved_id in self._scopes:
            raise SymbolError(f"Duplicate scope id: {resolved_id}")
        scope = Scope(resolved_id, name, ScopeKind.FUNCTION, parent)
        parent.children[name] = scope
        self._scopes[resolved_id] = scope
        return scope

    def get_scope(self, scope_id: str) -> Scope:
        try:
            return self._scopes[scope_id]
        except KeyError as error:
            raise SymbolError(f"Unknown scope: {scope_id}") from error

    def declare(
        self,
        name: str,
        *,
        scope_id: str = "module",
        kind: SymbolKind = SymbolKind.VARIABLE,
        origin_node_id: str,
        annotation: TypeDescriptor = ANY,
    ) -> Symbol:
        if not name.isidentifier() or keyword.iskeyword(name):
            raise SymbolError(f"Invalid Python identifier: {name!r}")
        scope = self.get_scope(scope_id)
        if name in scope.symbols:
            raise SymbolError(f"Duplicate symbol in scope {scope_id}: {name}")
        digest = hashlib.sha256(
            f"{scope_id}|{name}|{origin_node_id}|{kind.value}".encode("utf-8")
        ).hexdigest()[:20]
        symbol = Symbol(
            symbol_id=f"sym:{digest}",
            name=name,
            kind=kind,
            scope_id=scope_id,
            origin_node_id=origin_node_id,
            annotation=annotation,
        )
        scope.symbols[name] = symbol
        return symbol

    def resolve(self, name: str, *, scope_id: str = "module") -> Symbol:
        scope = self.get_scope(scope_id)
        current: Scope | None = scope
        while current is not None:
            symbol = current.symbols.get(name)
            if symbol is not None:
                return symbol
            current = current.parent
        raise SymbolError(f"Unresolved symbol: {name}")

    def all_symbols(self) -> tuple[Symbol, ...]:
        symbols = [
            symbol
            for scope in self._scopes.values()
            for symbol in scope.symbols.values()
        ]
        return tuple(sorted(symbols, key=lambda item: (item.scope_id, item.name)))
