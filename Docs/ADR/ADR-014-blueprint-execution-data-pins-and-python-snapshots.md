# ADR-014 — Blueprint Execution/Data Pins and Snapshot Interchange

- **Status:** Accepted for Phase 3.1
- **Date:** 2027-01-01
- **Scope:** Graph domain, Blueprint rendering, JSON persistence and Python snapshot interchange

## Context

A useful Blueprint graph must distinguish control-flow order from values passed between functions. Treating both as generic input/output pins allows invalid connections and makes the canvas difficult to understand.

Users also need backup formats that can be reopened. A JSON graph is canonical, while a Python export must not be mistaken for executable code generation before the Phase 4 engine exists.

## Decision

### Pin semantics

- The data model continues to use input and output pins.
- A pin whose data type is `exec` represents control flow, not a value.
- Execution pins connect only to execution pins.
- Data pins connect only to data pins.
- Data pin annotations do not restrict connections. Any data output may connect to any data input, regardless of annotation (`int`, `float`, `str`, `bool`, `any`, or another Python annotation).
- This follows Python runtime semantics: annotations are metadata and do not prevent rebinding a variable to a value of another type. Type information remains available for display, completion and future optional diagnostics, but Phase 3 does not enforce it as a static type checker.
- The reserved `exec` pin family is separate: execution connects only to execution, and data never connects to execution.
- New Blueprint nodes expose an execution input and output in a dedicated top lane.
- Typed value inputs and outputs remain on the node's left and right sides.
- Function-definition and function-reference nodes expose execution pins as well as typed parameter and return pins.

The domain graph enforces this rule. It is not merely a rendering convention.

### Legacy graph compatibility

- JSON graph schema version remains 1 for this additive pin presentation change.
- Graphs saved before execution pins existed are upgraded in memory when loaded into a Canvas.
- Missing execution pins are added by stable IDs `exec_in` and `exec_out`.
- The original JSON remains unchanged until the user explicitly saves the upgraded graph.
- Existing node and data-pin IDs remain intact so data connections can be preserved.

### Canonical JSON

JSON remains the authoritative, editable Blueprint backup format. The graph is validated before saving and loading. Atomic file replacement remains the persistence behavior.

A project-backed Python document continues to store its Blueprint sidecar under `.shsb/graphs/`; an additional Save As JSON action creates independent user backups.

### Python snapshot

- Exported Python snapshots contain the canonical graph structure as a `GRAPH_SPEC` JSON payload.
- Import parses the file with Python AST, accepts only the expected snapshot marker and literal `json.loads` payload, then validates the graph.
- The file is never imported or executed during restoration.
- A snapshot is a structural backup, not executable generated application code.
- Code Generation, IR-to-AST translation and execution remain Phase 4 responsibilities.

### Project references

- Project Explorer indexes Python files with `ast`; it does not import or execute files to inspect symbols.
- Top-level functions can be dragged into another document's Blueprint as typed function-reference nodes.
- The function reference records source path, import path, symbol identity, parameter contract and return type.
- Applying a Blueprint stages generated import/call scaffolding in the source editor. The user must explicitly save the source file.
- A changed or unresolved external function signature blocks applying stale scaffolding.
- Class-method invocation, arbitrary control-flow reconstruction and full round-trip synchronization are not part of this milestone.

## Consequences

- Visual flow order and value flow are unambiguous at the graph-domain level.
- Old JSON graph files remain openable without silent on-disk mutation.
- JSON and Python snapshot backups can be reopened as Blueprint documents.
- Users cannot mistake the Phase 3.1 snapshot for executable code generation.
- The Phase 4 implementation must build on this contract rather than redefining pin meaning.

## Acceptance checks

- A valid execution-to-execution connection is accepted.
- Execution-to-data and data-to-execution connections are rejected.
- Data connections across different annotations (for example `int` to `float`, `str` to `int`, and `any` to `int`) are accepted; execution-to-data and data-to-execution connections are rejected.
- Legacy JSON loads with execution pins added while preserving existing data-pin identities.
- JSON backup round-trips the graph.
- Python snapshot round-trips through AST/literal parsing and does not execute arbitrary module code.
- Cross-file function references retain signature identity and stage imports/calls only through explicit Apply.
