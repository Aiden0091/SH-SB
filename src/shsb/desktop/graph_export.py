"""Safe Python snapshot import/export for visual graphs before executable Phase 4 codegen."""

from __future__ import annotations

import ast
import json

from shsb.core.graph import Graph, GraphValidationError


SNAPSHOT_MARKER = "SH-SB Blueprint snapshot."


def graph_to_python_snapshot(graph: Graph) -> str:
    """Return valid Python containing canonical graph JSON as a data object.

    This is intentionally a structural snapshot, not executable code generation.
    Phase 4 owns translating Blueprint execution semantics into Python statements.
    """
    validation_errors = graph.validate()
    if validation_errors:
        raise ValueError("Cannot export an invalid graph: " + "; ".join(validation_errors))
    serialized = json.dumps(graph.to_dict(), ensure_ascii=False, separators=(",", ":"))
    python_string = json.dumps(serialized, ensure_ascii=False)
    return (
        '"""SH-SB Blueprint snapshot.\\n'
        "This file preserves graph structure; it does not execute the graph.\\n"
        "Executable Python generation is provided by the Phase 4 engine.\\n"
        '"""\\n\\n'
        "from __future__ import annotations\\n\\n"
        "import json\\n\\n"
        f"GRAPH_SPEC = json.loads({python_string})\\n"
    )


def graph_from_python_snapshot(source: str) -> Graph:
    """Decode a SH-SB Python snapshot using AST and literal parsing; never execute it."""
    try:
        module = ast.parse(source, filename="<SH-SB Python snapshot>")
    except SyntaxError as error:
        raise ValueError(f"Invalid Python snapshot syntax: {error}") from error

    if not module.body or not isinstance(module.body[0], ast.Expr):
        raise ValueError("This Python file is not an SH-SB Blueprint snapshot.")
    docstring = module.body[0].value
    if not isinstance(docstring, ast.Constant) or not isinstance(docstring.value, str):
        raise ValueError("This Python file is not an SH-SB Blueprint snapshot.")
    if not docstring.value.startswith(SNAPSHOT_MARKER):
        raise ValueError("This Python file is not an SH-SB Blueprint snapshot.")

    assignments = [
        item
        for item in module.body
        if isinstance(item, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "GRAPH_SPEC" for target in item.targets
        )
    ]
    if len(assignments) != 1:
        raise ValueError("Snapshot must contain exactly one GRAPH_SPEC assignment.")

    value = assignments[0].value
    if (
        not isinstance(value, ast.Call)
        or not isinstance(value.func, ast.Attribute)
        or not isinstance(value.func.value, ast.Name)
        or value.func.value.id != "json"
        or value.func.attr != "loads"
        or len(value.args) != 1
        or value.keywords
    ):
        raise ValueError("Snapshot GRAPH_SPEC must use the expected json.loads literal form.")

    try:
        serialized = ast.literal_eval(value.args[0])
        if not isinstance(serialized, str):
            raise ValueError("Snapshot GRAPH_SPEC must contain a JSON string.")
        payload = json.loads(serialized)
        return Graph.from_dict(payload)
    except (ValueError, TypeError, json.JSONDecodeError, GraphValidationError) as error:
        raise ValueError(f"Unable to restore Blueprint from Python snapshot: {error}") from error
