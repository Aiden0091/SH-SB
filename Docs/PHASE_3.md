# Phase 3 — Unified Canvas & Graph Engine

## Scope and deliverables

This phase provides the first usable node editor and a shared graph model. The implementation includes:

- Framework-independent node, pin, connection and group entities.
- Stable unique identifiers and pin direction/type validation.
- Qt Graphics View rendering for nodes, pins and curved connections.
- A node palette supporting drag-and-drop creation on the canvas.
- Node movement, single/multi-selection, grouping and deletion.
- Mouse-wheel zoom and middle-button panning.
- Command-based undo/redo with rollback of failed mutations.
- Versioned JSON graph serialization and atomic file replacement.
- Desktop actions for adding, opening and saving graph documents.

## Graph invariants

The graph rejects duplicate or empty node/pin identifiers, invalid pin directions, unknown endpoints,
self-connections, duplicate connections, incompatible concrete pin types and inconsistent group membership.
The domain package does not import Qt.

The current schema version is 1. Unknown schema versions are rejected; forward/backward schema migration
is not part of this phase.

## Acceptance verification

The automated suite verifies:

- A 30-node / 50-connection round-trip through the graph serializer and file store.
- Qt scene construction that renders all 30 nodes and 50 connections.
- Actual Qt mouse events for pin linking, node dragging, panning and keyboard undo.
- Drag-and-drop node creation from the Node Palette.
- Undo/redo for add, connect, move, group and delete operations.
- Rejection of invalid connections and malformed node palette payloads.
- Rollback of graph state when a command fails after a partial mutation.

Run the reproducible smoke benchmark with:

```bash
uv run python scripts/phase3_smoke.py
```

## User test guide

See [Phase 3 terminal and manual test guide (Persian)](PHASE_3_TESTING_FA.md).

## Explicit non-goals

Python code generation and graph execution belong to Phase 4. The visual UI designer and its
component properties inspector belong to Phase 5. Plugin SDK/runtime and registry management
belong to Phases 6 and 7. Project Explorer and general desktop localization are Phase 2 concerns.
