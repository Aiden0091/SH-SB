# ADR-018 — Python Dynamic Data Types and Advisory Diagnostics

- **Status:** Proposed
- **Date:** 2027-01-01
- **Scope:** Data pins, Type Descriptors, compiler diagnostics and static analysis

## Context

ADR-014 defines data-to-data connections as permissive because Python variables are dynamically typed. Phase 4 also needs Type Descriptors for editor hints, signatures, diagnostics and future specialized nodes. Without a clear policy, the compiler could accidentally turn annotations into connection restrictions or implicit casts.

## Decision proposed

- Execution and data remain separate pin families; cross-family connections are hard errors.
- Any data output may connect to any data input by default.
- Type Descriptors describe expected/known values and support display, completion and analysis.
- Annotation mismatch is not a connection error and never causes an implicit cast.
- Python runtime semantics remain authoritative; type-related failures surface as Python exceptions.
- Static analysis is advisory by default. Warnings identify the operation and source node.
- Optional Strict Diagnostics may promote selected diagnostics to compile errors. It does not change runtime behavior or add implicit conversions.
- Explicit conversion Nodes generate explicit Python calls such as int(value), str(value) or a documented constructor.
- Unknown external types remain opaque descriptors and do not block compilation unless a Node requires unavailable semantics.

### Type Descriptor requirements

The versioned descriptor must support built-in atoms, None, Any, unions, generic containers, callables, project symbols and namespaced extension types. It must serialize without importing referenced modules.

## Consequences

- Visual wiring remains consistent with Python's dynamic runtime model.
- Type hints improve authoring without imposing a false static type system.
- Diagnostics need severity and policy profiles.
- Explicit conversion is visible in the Graph and generated source.

## Alternatives considered

1. **Exact pin-type matching:** rejected because it contradicts the adopted Python-dynamic connection policy.
2. **Automatic casts:** rejected because they hide behavior and may be lossy.
3. **No Type Descriptor:** rejected because the editor/compiler need signature metadata and useful diagnostics.
4. **Mandatory static typing:** deferred; it requires a much larger analysis contract and can misrepresent Python.

## Acceptance checks

- int-to-str, str-to-int and Any-to-int data connections are accepted by default.
- Execution-to-data and data-to-execution remain rejected.
- No silent cast appears in generated AST/source.
- Advisory mismatch diagnostics do not block default compilation.
- Explicit conversion Nodes generate explicit Python conversion calls.
