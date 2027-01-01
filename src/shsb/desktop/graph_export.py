"""Safe Python snapshot export for visual graphs before executable Phase 4 codegen."""

from __future__ import annotations

import json

from shsb.core.graph import Graph


def graph_to_python_snapshot(graph: Graph) -> str:
    """Return valid Python containing the canonical graph JSON as a data object.

    This is intentionally a structural snapshot, not executable code generation.
    Phase 4 owns translating Blueprint execution semantics into Python statements.
    """
    validation_errors = graph.validate()
    if validation_errors:
        raise ValueError("Cannot export an invalid graph: " + "; ".join(validation_errors))
    serialized = json.dumps(graph.to_dict(), ensure_ascii=False, separators=(",", ":"))
    python_string = json.dumps(serialized, ensure_ascii=False)
    return (
        '"""SH-SB Blueprint snapshot.\n'
        "This file preserves graph structure; it does not execute the graph.\n"
        "Executable Python generation is provided by the Phase 4 engine.\n"
        '"""\n\n'
        "from __future__ import annotations\n\n"
        "import json\n\n"
        f"GRAPH_SPEC = json.loads({python_string})\n"
    )
