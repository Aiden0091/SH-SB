import pytest

from shsb.compiler.symbols import ScopeKind, SymbolError, SymbolKind, SymbolTable
from shsb.ir.types import INT, STR


def test_symbol_table_resolves_nearest_lexical_binding():
    table = SymbolTable()
    module_symbol = table.declare(
        "value", origin_node_id="node-module", annotation=INT
    )
    function_scope = table.create_function_scope("calculate")
    function_symbol = table.declare(
        "value",
        scope_id=function_scope.scope_id,
        origin_node_id="node-local",
        annotation=STR,
    )

    assert table.resolve("value", scope_id=function_scope.scope_id) == function_symbol
    assert table.resolve("value") == module_symbol
    assert function_scope.kind is ScopeKind.FUNCTION


def test_function_scope_can_resolve_enclosing_symbols():
    table = SymbolTable()
    outer = table.create_function_scope("outer")
    table.declare("shared", scope_id=outer.scope_id, origin_node_id="outer-node")
    inner = table.create_function_scope("inner", parent_scope_id=outer.scope_id)

    assert table.resolve("shared", scope_id=inner.scope_id).scope_id == outer.scope_id


def test_same_scope_duplicate_is_rejected_but_shadowing_is_allowed():
    table = SymbolTable()
    table.declare("item", origin_node_id="module-item")
    local = table.create_function_scope("work")
    table.declare("item", scope_id=local.scope_id, origin_node_id="local-item")

    with pytest.raises(SymbolError, match="Duplicate symbol"):
        table.declare("item", scope_id=local.scope_id, origin_node_id="duplicate")


@pytest.mark.parametrize("name", ["class", "not-valid", "1value", ""])
def test_invalid_python_identifiers_are_rejected(name):
    table = SymbolTable()

    with pytest.raises(SymbolError, match="Invalid Python identifier"):
        table.declare(name, origin_node_id="bad-node")


def test_symbol_ids_are_deterministic_for_same_declaration_identity():
    first = SymbolTable().declare("count", origin_node_id="node-1", kind=SymbolKind.VARIABLE)
    second = SymbolTable().declare("count", origin_node_id="node-1", kind=SymbolKind.VARIABLE)

    assert first.symbol_id == second.symbol_id
