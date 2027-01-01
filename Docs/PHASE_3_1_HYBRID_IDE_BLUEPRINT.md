# SH-SB Phase 3.1 — Hybrid IDE / Blueprint UX

## Goal and acceptance contract

A Python source file is a single shared document with two views: **Code** and **Blueprint**. Code remains authoritative. Blueprint structure is derived from Python AST and persisted in a project sidecar. Dragging a project function into another file's Blueprint creates a typed callable reference; an explicit apply command generates imports and call scaffolding into a managed source block.

## User-facing capabilities

- Python editor: syntax highlighting for Python keywords, built-ins, strings, numbers, decorators, comments and definitions; line-number gutter; Ctrl+Space and prefix completion for built-ins, keywords and project-level functions/classes.
- Multi-file workspace: opening a Python file creates paired Code and Blueprint tabs backed by one `HybridDocumentSession`.
- File-as-node: each opened Python file has a module node; dragging another file into the Blueprint adds a module reference node.
- Function-as-node: top-level functions are parsed without executing source. Their positional-only, positional-or-keyword, variadic, keyword-only and keyword-variadic parameter kinds, annotations, default values, return type, signature and import path become node metadata and typed pins.
- Real project imports: a dragged function reference is resolved against the current project root and becomes a generated import/call scaffold when Apply Blueprint is requested.
- Safe synchronization: Code edits are debounced and reparsed into graph definitions. Syntax errors leave the last valid graph intact. User-created nodes and file/function references survive source refresh. Connections are retained only while their source and target pin identities, directions and types remain valid; stale edges are removed with a warning. Saving a referenced source file refreshes open dependent documents.
- Graph UX: type/category-specific node headers, curved directional connections, node search (Ctrl+K), right-click context actions, clickable mini-map, pan/zoom, selection, grouping, delete and Undo/Redo.
- Project Explorer: Python files, top-level functions, classes and methods are indexed using `ast`; source files are never imported or executed during indexing.

## Data layout

For source file `src/app/main.py`, the graph sidecar is stored under:

```text
.shsb/graphs/src/app/main.py.graph.json
```

The graph schema stores stable node ids and JSON-safe metadata including node kind, source path, import path, symbol, parameter list, defaults, signature, and original function name. Python source stays in its normal project path.

## Synchronization safety

- Typing in Code updates the graph view only after successful AST parsing.
- Incomplete or syntactically invalid source does not overwrite the last valid graph.
- Drag & Drop never changes the source file. Non-Python project assets become path-reference nodes; they are not emitted as fake Python imports.
- Source files are saved atomically and their original newline convention is preserved. An external disk edit is detected and blocks overwrite.
- Closing a modified Code/Blueprint document prompts Save, Discard or Cancel. Discard reloads the on-disk source before its graph sidecar is refreshed; application exit also checks every modified source tab.
- Apply Blueprint stages changes in the Code editor; the user must explicitly save with Ctrl+S.
- Generated imports and calls are isolated between:
  - `# <shsb:generated-imports-and-calls>`
  - `# </shsb:generated-imports-and-calls>`
- Multiple generated blocks cause synchronization to stop rather than risk rewriting ambiguous content.
- Function calls use pin connections as argument expressions and preserve Python's argument kinds, including `/`, `*args`, keyword-only parameters and `**kwargs`. A changed or missing external signature blocks Apply until the dependent Blueprint is refreshed. Unconnected required parameters are emitted as `None` with a TODO comment.
- Function references target top-level Python functions. Class methods are indexed for discovery but are not callable reference nodes in this milestone.
- Graph inputs may accept multiple incoming connections (fan-in); this is an explicit graph-model contract and is covered by validation and scale tests.
- Full arbitrary Python Code-to-Graph round-tripping, control-flow reconstruction, debugger integration and safe execution remain later milestones.

## Automated test commands

```powershell
uv sync --group dev --locked
uv run ruff format --check .
uv run ruff check .
$env:QT_QPA_PLATFORM = "offscreen"
uv run pytest -ra
uv run python scripts/phase3_smoke.py
```

## Required acceptance tests

1. Syntax highlighting, line numbers, completion popup and insertion.
2. Code and Blueprint tabs share the same session and graph model.
3. Drag a top-level function from another project file; verify fully qualified import path, signature, parameter pins, sidecar persistence, and generated import/call output.
4. Modify a Python file and verify AST graph refresh; apply a graph rename/call and verify only managed source areas change; malformed source must not destroy the previous graph.
5. Exercise node search, right-click actions, mini-map navigation, drag-drop, connections and Undo/Redo using QtTest.
6. Open several Python files and verify paired tabs, project navigation and per-file sidecars.
7. CI must pass on Windows and Ubuntu, including Ruff formatting/lint, all pytest UI/model tests and the 30-node/50-connection render smoke test.

## Definition of done

Do not mark Phase 3.1 complete until every listed acceptance item is covered by tests, the GitHub Actions matrix is green on both operating systems, and an interactive desktop smoke test is completed. No merge to the default branch is implied by a green CI run.
