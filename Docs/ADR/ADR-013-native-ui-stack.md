# ADR-013 — Native Qt UI Stack for Phase 3.1

- **Status:** Accepted for Phase 3.1
- **Date:** 2027-01-01
- **Decision owners:** SH-SB maintainers
- **Scope:** Desktop shell, Blueprint canvas and Python source editor

## Context

SH-SB needs a dockable multi-document desktop workspace with a visual Blueprint editor and a Python editor. Two external candidates were evaluated in an isolated branch:

- NodeGraphQt for node rendering, ports, palette, property widgets, grouping and graph sessions.
- QTMonaco for embedding Monaco Editor through Qt WebEngine and a QWebChannel bridge.

The evaluation was intentionally isolated. It did not modify product runtime dependencies, `pyproject.toml`, `uv.lock`, or the MIT project license.

## Evidence from the evaluation

### NodeGraphQt

- The published PyPI 0.6.44 package fails on Python 3.12 because its menu module imports the removed `distutils.version.LooseVersion`.
- A pinned upstream source snapshot was tested successfully on Windows and Ubuntu with the current PySide6 environment.
- PySide6 is not a strong formal compatibility guarantee in the candidate's package metadata.
- NodeGraphQt owns a graph/session model separate from `shsb.core.graph`. Replacing the SH-SB domain graph would create two competing sources of truth.
- Its visual framework does not provide SH-SB's execution/data pin contract as native domain semantics. SH-SB would still need to own validation and an adapter.
- The isolated prototype and save/load probe passed; this is feasibility evidence, not production acceptance.

### QTMonaco

- QTMonaco 0.12.1 is BSD-3-Clause; Monaco Editor itself is MIT. Distribution must preserve all relevant notices.
- The JavaScript bridge and text round-trip were verified on Windows and Ubuntu.
- The candidate's default language-server supervisor uses POSIX-specific process APIs. The evaluation used an experiment-only portable process owner and replaced a module-level provider lookup at runtime.
- That monkey-patched workaround is not an acceptable production integration boundary.
- The probe did not validate the complete editor lifecycle required by SH-SB: file URI handling, dirty state, close/reopen, diagnostics, language-server restarts and robust process termination.

## Decision

For Phase 3.1, SH-SB will keep a native PySide6 presentation stack:

1. `QMainWindow`, `QDockWidget`, `QTabWidget` and Qt actions for the workspace shell.
2. SH-SB-owned `QGraphicsView` / `QGraphicsScene` presentation for Blueprint nodes and connections.
3. `shsb.core.graph` remains the single canonical graph model and persistence contract.
4. A SH-SB-owned Blueprint node renderer displays execution-flow pins separately from typed data pins.
5. The existing PySide6 source editor remains the baseline editor for this milestone. It provides syntax highlighting, line numbers and basic completion, but it is not represented as feature-equivalent to VS Code or Monaco.

NodeGraphQt and QTMonaco will not be added to runtime dependencies and no third-party source will be copied or vendored as part of this decision.

## Consequences

### Positive

- One graph domain model and one persistence format remain authoritative.
- No second graph/session state must be synchronized with SH-SB commands or undo history.
- Windows and Linux support stays on the already tested PySide6 foundation.
- The MIT core license and current dependency lock remain unchanged.
- Execution/data semantics, schema migration and security validation remain under SH-SB control.

### Negative

- SH-SB must maintain its own visual node renderer and editor features.
- The source editor will not provide full Monaco/VS Code features such as complete LSP diagnostics, semantic refactoring, extension support or advanced multi-cursor editing in Phase 3.1.
- UI polish and accessibility remain product responsibilities rather than being delegated to an external widget.

## Reconsideration gates

Re-evaluate an external candidate only when all of the following are available:

- A supported, documented PySide6 integration path for Windows and Linux.
- A stable adapter that preserves SH-SB node, pin, connection and symbol IDs.
- A single owner for undo/redo and canonical graph persistence.
- Full lifecycle tests, including open/save/close/reopen, dirty state, diagnostics and process cleanup.
- A dependency and transitive-license review with notices in packaged artifacts.
- Performance and memory measurements on representative projects, not only smoke tests.

## Rollback

Because no candidate dependency was integrated, rollback requires no product dependency change. The experimental PR can be closed while retaining its branch and evidence for future reference.
