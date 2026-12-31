# SH-SB Phase 3.1 — Hybrid IDE / Blueprint UX

## Product direction
SH-SB is a hybrid Python IDE and visual programming environment. Project files should be first-class documents with source and graph representations. The intended interaction model combines node-based creative tools and visual scripting with a conventional Python IDE. Python remains the source of truth.

## UX principles
- One project, multiple representations: source and graph views share project context.
- Code remains authoritative: visual operations must not silently rewrite source until a reversible synchronization contract exists.
- Discoverability: every visible control must work or be visibly disabled with an explanation.
- Contextual inspector: properties reflect the current selection.
- Typed visual language: node categories have distinct headers, labels and data-type colors.
- Progressive disclosure: explorer, palette, inspector, console and editor are dockable and resizable.
- Keyboard-first: common actions have shortcuts and appear in menus.

## Phase 3.1 scope
- Project explorer for Python and common project files.
- Source editor surface with explicit save support.
- Graph and code workspace modes.
- Dragging Python files, classes and top-level functions from the project explorer onto the graph creates visual reference nodes.
- Function nodes expose parsed parameter names as input pins.
- Context-aware node inspector.
- Differentiated node rendering and cohesive dark/light design system.
- Existing graph model, validation, undo/redo and JSON persistence remain the foundation.

## Safety and correctness boundaries
- Dragged function references are visual references, not executable imported calls yet.
- Python source is indexed with ast and never executed during indexing.
- Syntax errors and unreadable files do not crash the explorer.
- File writes happen only through explicit Save.
- This milestone does not claim bidirectional code/graph synchronization, Python execution, debugger, type inference or language-server support.

## Follow-up milestones
1. Add stable file/symbol identity to graph schema and migration tests.
2. Implement bidirectional document synchronization and conflict resolution.
3. Add import resolution, signature/type extraction and safe call-node generation.
4. Add code generation, validation and execution behind explicit user actions.
5. Add accessibility, command palette, recent projects and visual regression coverage.
