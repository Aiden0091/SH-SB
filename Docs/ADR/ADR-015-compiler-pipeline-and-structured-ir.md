# ADR-015 — Compiler Pipeline and Structured Intermediate Representation

- **Status:** Proposed
- **Date:** 2027-01-01
- **Scope:** Graph validation, semantic lowering, IR and Python AST generation

## Context

The Phase 3.1 Graph model is a persistence/editing model. It has stable nodes, pins and connections, but does not fully express lexical scopes, structured regions, expression semantics, function bodies or runtime effects.

Generating Python directly from Graph traversal or concatenating source strings would couple persistence to Python syntax, make control flow ambiguous and make diagnostics difficult to test independently.

## Decision proposed

Adopt a staged, Qt-independent compiler pipeline:

**Graph → Structural Validation → Semantic Analysis → Structured IR → Python AST → Source + Source Map**

### IR shape

The MVP IR is structured and Python-oriented but independent of Qt and Python AST classes. It contains module/function/scope/block structures, statements, expressions, imports, symbols, diagnostics and source origins.

MVP constructs include assignment, expression, print/input, if, for, while, try/except/else/finally, raise, return, break, continue, calls, constants, operators and common containers.

### Structured IR rather than SSA

Use structured statement/expression IR for the first release. Do not require SSA conversion or phi nodes for MVP. A future optimizer or alternate backend may introduce a separate lowering stage.

### Control-flow rules

- Execution order is explicit; canvas position never defines semantics.
- Arbitrary execution cycles are rejected. Loops are explicit structured regions.
- Arbitrary data dependency cycles are rejected for MVP.
- Joins require an explicit semantic construct.
- Break/Continue are valid only inside loops; Return only inside functions.
- Side-effecting nodes are execution-triggered; pure nodes lower to expressions.
- Unknown or incompatible Node Definition versions block compilation.

### Type semantics

Data pin annotations are advisory by default and do not restrict data connections. The compiler may emit optional diagnostics, but must not introduce silent casts or alter Python runtime behavior. Execution/data separation remains a hard invariant.

### Node Definitions

A versioned Node Registry supplies stable type IDs, pin contracts, purity/effect classification, validators and semantic-lowering handlers. Serialized Graphs reference definitions by ID/version; they do not serialize executable handlers.

## Consequences

- Graph persistence remains independent from compiler internals.
- IR can be tested without Qt and can later support other generators.
- Node semantics become explicit and reviewable.
- More explicit graph constructs (Sequence, Branch, Loop, Join) may be needed.
- The compiler rejects ambiguous or unsupported graphs instead of guessing.
- The MVP is not an optimizing compiler and does not promise arbitrary Python decompilation.

## Alternatives considered

1. **Direct Graph-to-source generation:** rejected because traversal, scope, diagnostics and code ownership become tightly coupled.
2. **Graph-to-Python-AST without IR:** rejected because semantic analysis and AST generation would remain inseparable and harder to test.
3. **SSA-first compiler:** deferred; unnecessary complexity for a first structured Python backend.
4. **Execute Graph directly in the UI:** rejected because runtime semantics would diverge from generated Python and risk blocking the desktop process.

## Acceptance checks

- Graph lowering produces deterministic IR fixtures.
- IR validation catches illegal scope/control-flow placement.
- Compiler core imports no Qt modules.
- Unsupported nodes produce node-linked diagnostics.
- Python AST generation consumes IR only, never graphics objects.
