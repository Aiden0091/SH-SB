# Phase 3 — Unified Canvas & Graph Engine

This phase introduces a shared visual canvas and an initial typed graph domain.

## Implemented scope

- Framework-independent node, pin, connection and group data model.
- Input/output direction and basic concrete-type validation.
- Duplicate, invalid-endpoint and self-connection rejection.
- Qt Graphics View canvas with node rendering, selection and multi-selection.
- Node creation, pin-to-pin connection, node movement, grouping and deletion.
- Mouse-wheel zoom and middle-button pan.
- Snapshot-based undo/redo for graph editing.
- Versioned JSON graph serialization with atomic file replacement.
- Desktop menus for graph creation, opening and saving.

## Acceptance test

The automated graph round-trip test creates 30 nodes and 50 connections, serializes the
document, restores it, and checks that the restored graph has the same data.

## Known boundaries

This is the initial canvas foundation. It does not include graph execution, Python code
generation, advanced node templates, plugin loading, collaboration, or schema migration
beyond the first document schema. Those remain later-phase work.
