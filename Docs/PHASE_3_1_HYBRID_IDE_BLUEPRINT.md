# SH-SB Phase 3.1 — Hybrid IDE / Blueprint Workspace

**Status:** Implementation candidate; automated CI and interactive desktop acceptance are separate gates.  
**Target platforms:** Windows 10/11 and supported Linux desktop  
**Canonical UI stack:** PySide6 + SH-SB-owned Blueprint renderer  
**Canonical graph model:** `shsb.core.graph`

## 1. Purpose

Phase 3.1 turns the Phase 3 graph canvas into a practical hybrid development workspace. A project file can be opened as Code and Blueprint views, project symbols can be referenced as nodes, and the user can switch between the paired views without creating competing document models.

This phase improves the desktop experience and Blueprint editing. It does **not** include executable graph code generation or graph execution; those remain Phase 4.

## 2. User-facing acceptance scope

### 2.1 Welcome and project workspace

- On a fresh launch, show a Welcome page instead of an empty graph.
- Provide New Project, Open Project, Open File and New Blueprint actions.
- Show recent projects and persist the recent-project list using application settings.
- Opening a recent item must validate that its directory still exists.
- Creating a project creates a starter `main.py` and a minimal `pyproject.toml`.
- Project Explorer shows project folders, source and common project files.
- Project Explorer offers New File, New Folder, Rename, Delete (with confirmation) and Refresh.
- Project-root deletion is prohibited. Paths must remain inside the project. Symlinks/junctions are not followed by recursive indexing.
- Opening a JSON graph loads it in Blueprint mode. Opening a SH-SB Python snapshot also restores Blueprint mode through AST parsing, not Python execution.

### 2.2 Window and panel management

- Project Explorer, Node Library, Inspector and Output are movable, floatable and closable docks.
- The View > Panels menu exposes Qt's actual dock visibility actions.
- The main toolbar is movable.
- Dock arrangement and main-window geometry are persisted between launches.
- Reset Window Layout restores a usable default arrangement.
- Workspace tabs can be reordered and closed; Code and Blueprint views for a paired Python document close together with a Save / Discard / Cancel lifecycle.

### 2.3 Code / Blueprint paired documents

A Python source file is the source of truth for code-backed documents.

- Opening a Python file in an opened project creates paired Code and Blueprint tabs sharing one `HybridDocumentSession`.
- F7 switches to Code; F8 switches to the paired Blueprint.
- Code is parsed with Python AST. Project files are not imported or executed for discovery.
- Syntax errors preserve the last valid Blueprint structure and report a parse error.
- Source save is atomic, preserves newline convention and checks for external disk modifications before overwrite.
- Blueprint changes are applied only to the managed generated block and explicitly renamed definition tokens.
- Apply Blueprint stages edits in the editor; saving the source remains an explicit user action.
- Applying stale or missing function references is rejected with an actionable error.
- The editor provides Python syntax highlighting, line numbers and basic keyword/built-in/project-symbol completion. Full LSP, semantic refactoring and VS Code extension compatibility are not acceptance claims for Phase 3.1.

### 2.4 Blueprint node contract

Every standard Blueprint node has two separate pin families:

1. **Execution flow:** an execution input and execution output in a dedicated top lane.
2. **Data flow:** typed value inputs on the left and typed value outputs on the right.

Domain validation is mandatory:
- execution connects only to execution;
- data connects only to data, regardless of Python annotation;
- Python annotations are descriptive hints, not runtime connection restrictions; `int`, `float`, `str`, `bool` and `any` data pins may connect to one another;
- execution pins remain a separate family and cannot connect to data pins;
- incompatible concrete data types are rejected.

Function definitions and project function references expose execution pins plus typed parameter pins and a typed return pin. Function references retain their stable source-file and symbol identity.

The node card renderer must visually distinguish the header/type, execution lane, data pins, selected state and connection direction. Node movement updates connection paths live.

### 2.5 Cross-file project references

- Project Explorer indexes top-level functions, classes and methods with AST.
- A top-level function can be dragged from another Python file into the active Blueprint.
- The node retains its relative source path, qualified import path, symbol name, signature, parameter kinds/defaults/annotations, async flag and return type.
- Saving the referenced source and refreshing the dependent Blueprint updates the reference contract.
- Apply Blueprint creates a managed import/call scaffold from connected value expressions.
- Class methods are indexed for browsing but are not callable references in this milestone.
- Arbitrary Python control-flow reconstruction and unrestricted Code-to-Blueprint round-tripping are out of scope.

### 2.6 Save and backup interchange

| Action | Output | Reopen behavior |
|---|---|---|
| Autosave project-backed Blueprint | `.shsb/graphs/<source>.graph.json` | Paired Blueprint opens with its Python file |
| Save Blueprint As JSON | Standalone versioned JSON graph | Open Blueprint loads it as nodes |
| Export Python Snapshot | Valid Python file containing `GRAPH_SPEC` | Open Python Snapshot restores nodes without executing it |

The Python Snapshot is a structural interchange/backup format, not generated executable application code. Phase 4 owns IR, Python AST generation, code preview and execution.

### 2.7 Legacy JSON behavior

When a pre-execution-pin schema-v1 graph is opened, Canvas migration adds missing `exec_in` and `exec_out` pins in memory. Existing data pin IDs and edges must remain unchanged. The original file is rewritten only after an explicit save.

## 3. UI Stack decision

Phase 3.1 uses the native Qt stack:

- `QMainWindow`, `QDockWidget`, `QTabWidget` and Qt actions for the workspace.
- The SH-SB graph model and custom `QGraphicsView` / `QGraphicsScene` renderer for Blueprint.
- The current PySide6 text editor as the baseline source editor.

NodeGraphQt and QTMonaco were evaluated in an isolated experiment branch. Their code and packages are not integrated into product runtime. The reasons and reconsideration criteria are recorded in:

- [ADR-013 — Native Qt UI Stack](ADR/ADR-013-native-ui-stack.md)
- [ADR-014 — Execution/Data Pins and Python Snapshots](ADR/ADR-014-blueprint-execution-data-pins-and-python-snapshots.md)

No external source code may be copied, vendored or added as a runtime dependency without a separate license review, compatibility evidence and explicit adoption decision.

## 4. Automated validation

Run from the repository root:

```powershell
uv lock --check
uv sync --group dev --locked
uv run ruff format --check .
uv run ruff check .
$env:QT_QPA_PLATFORM = "offscreen"
uv run pytest -ra
uv run python scripts/phase3_smoke.py
```

The CI matrix must pass on Windows and Ubuntu. The graph smoke test must serialize, restore and render at least 30 nodes and 50 connections. Dedicated tests cover data/exec isolation, legacy graph migration, Python snapshot round-trip, file explorer safety, Welcome/recent projects and paired document synchronization.

## 5. Interactive desktop acceptance

Automated tests do not replace this gate. A human must launch the actual Windows and Linux desktop application and verify:

- Welcome page appears on fresh launch and recent projects open the intended folder.
- New Project creates a valid folder, `main.py` and `pyproject.toml`.
- Dock panels can be dragged to new dock areas, floated, closed and restored from View > Panels.
- The changed layout survives application restart; Reset Window Layout works.
- Project Explorer creates, renames, opens, refreshes and safely deletes project items.
- A Python file opens paired Code / Blueprint tabs; F7 and F8 switch to the correct paired view.
- A function from a second file can be dragged into the Blueprint; parameter and return pins show the expected annotations.
- Execution pins appear in the top lane and data pins appear on the sides. Execution-to-data connections are rejected; valid execution and data connections are accepted.
- Editing and saving the referenced file refreshes its callable node; stale signatures block Apply.
- Apply Blueprint stages the managed import/call block; manually saving the editor writes the Python source.
- Save As JSON reopens the same nodes and links.
- Export Python Snapshot reopens as a Blueprint without executing the file.
- A legacy JSON graph opens and can be saved after in-memory execution-pin migration.
- Close tabs and exit with modified code, confirming Save / Discard / Cancel behavior.
- Test the same core paths on both Windows and Linux.

Record platform, commit SHA, tester, date, result and any screenshots/logs before closing the acceptance gate.

## 6. Definition of Done

Phase 3.1 may be declared complete only when all of the following are true:

- All user-facing scope items above are implemented.
- The Windows and Ubuntu CI matrix is green at the exact candidate commit.
- No third-party candidate has been integrated without approval and license review.
- The interactive desktop acceptance checklist is completed on Windows and Linux.
- No unresolved P0/P1 data-loss, document-corruption, graph-validity or project-boundary bug remains.
- Master Roadmap, ADRs, test guide and PR description agree on the delivered scope.
- The PR targets `main`, its diff contains only the intended Phase 3.1 work, and it is merged after all gates pass.

## 7. Explicitly deferred to Phase 4 or later

- Executable Python code generation from arbitrary Blueprint control flow.
- Graph runtime, isolated execution worker, console tracebacks and debugger integration.
- Full bidirectional synchronization for arbitrary Python syntax and control-flow constructs.
- Callable class methods and advanced symbol/import resolution.
- Full LSP diagnostics, semantic refactoring and VS Code extension compatibility.
- Visual UI Designer, Plugin SDK, Plugin Manager and AI/ML extensions.
