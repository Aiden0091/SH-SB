# Phase 4 — Engineering Backlog

**Specification:** [PHASE_4_PYTHON_ENGINE_SPEC.md](PHASE_4_PYTHON_ENGINE_SPEC.md)  
**Status:** Proposed backlog; implementation starts only after Phase 4.1 architecture gates.  
**Priority:** P0 = required for MVP; P1 = important follow-up; P2 = deferred extension.

Tasks are ordered by dependency. A task is complete only when its acceptance checks pass.

## Phase 4.1 implementation status

**Cross-platform baseline passed:** commit `c2ea5421f3f7268c0d66ff830b44962cabe39d78` passed GitHub Actions on Windows and Ubuntu: lockfile verification, Ruff format, Ruff lint, **106/106 pytest on each OS**, and the existing Canvas 30-node / 50-connection smoke test. This validates the current vertical slice, not the full Phase 4.1 semantic contract or Phase 4 MVP.

This status reflects the current engineering branch and is intentionally separate from the full Phase 4 Definition of Done.

| ID | Status | Evidence / remaining boundary |
|---|---|---|
| P4-001 | In review | Specification and ADR-015…018 are proposed; explicit architecture acceptance remains a review gate. |
| P4-002 | Implemented | Versioned Node/Pin Definition dataclasses, validation and JSON schema serialization. |
| P4-003 | Implemented | Registry duplicate/version checks, latest lookup and declarative registry serialization. |
| P4-004 | Implemented | Recursive Type Descriptor model for atoms, generics, unions, callables, symbols and opaque types. |
| P4-005 | Implemented | Stable diagnostic codes, severity, source IDs, remediation and deterministic ordering. |
| P4-006 | Partial (P4.1 slice) | Linear Start→Effect→End semantics, explicit fan-in/fan-out rejection and cycle detection. Structured Join/Branch/Loop semantics remain later work. |
| P4-007 | Implemented (initial) | Qt-independent Graph semantic validator for definitions, pin contracts, entry/terminator, required inputs, reachability and cycles. |
| P4-008 | Implemented (initial) | Versioned Module/Block/Function/Symbol/Parameter plus Literal/Print IR and source origins. |
| P4-009 | Implemented (initial) | IR structural validation and deterministic JSON serializer/deserializer. |
| P4-010 | Implemented (vertical slice) | Deterministic Graph→IR for Start→Print*→End with Literal data sources. Other expressions/effects are intentionally unsupported. |
| P4-011 | Implemented (model) | Lexical module/function scopes, shadowing, deterministic symbols and unresolved-name errors; Graph-node binding is extended in P4.2. |
| P4-012 | Pending | Re-estimate after Windows/Linux CI and user review of the Graph→IR contract. |

This is not the complete P4.1 backlog exit by itself: unresolved decisions around joins, effect-node data outputs and loop-carried values must be closed before P4.2 expands the Node catalog.


## Milestone P4.1 — Contracts, Node Registry and IR

**Exit gate:** executable semantics and a serializable, validated IR exist. Do not start source generation or worker execution before this gate.

| ID | Priority | Task | Dependencies | Acceptance |
|---|---|---|---|---|
| P4-001 | P0 | Review and accept Specification and ADR-015…018 | Phase 3.1 | Architecture review recorded; open decisions listed |
| P4-002 | P0 | Define Node Definition schema and stable type/pin IDs | P4-001 | Schema/version/migration tests; UI metadata separate |
| P4-003 | P0 | Implement built-in Node Registry with duplicate/version checks | P4-002 | Unknown/duplicate/incompatible definitions produce diagnostics |
| P4-004 | P0 | Define Type Descriptor serialization | P4-001 | Annotations round-trip; dynamic connections remain permissive |
| P4-005 | P0 | Define stable Diagnostic model and codes | P4-001 | Diagnostics identify node/pin/edge and remediation |
| P4-006 | P0 | Specify execution order and data evaluation | P4-001,P4-002 | Sequence, fan-in/out, reachability and cycles tested |
| P4-007 | P0 | Implement Qt-independent Graph semantic validator | P4-002…P4-006 | Valid/invalid graph fixtures cover control flow and symbols |
| P4-008 | P0 | Define IR schema, IDs, origins and versioning | P4-001,P4-004,P4-005 | Versioned fixtures; no Qt types/executable payloads |
| P4-009 | P0 | Implement IR validator and serializer | P4-008 | Invalid scopes/expressions/control flow rejected |
| P4-010 | P0 | Implement Graph-to-IR lowering for module, expressions and simple sequence | P4-007,P4-009 | Deterministic Graph-to-IR snapshots |
| P4-011 | P0 | Implement lexical scopes and symbol resolution | P4-007,P4-008 | Local/function/branch/loop scope tests |
| P4-012 | P0 | Re-estimate Phase 4 after an IR vertical slice | P4-010 | Scope, risks and estimate published |

### P4.1 decisions that must close

- Node Definition schema and migration behavior.
- Execution joins: explicit Join node or restricted structured-region contract.
- Semantics of data produced by effect nodes.
- Loop body/exit and loop-carried values.
- Function fall-through and implicit None return.
- Module entry point and multiple graph documents per project.
- Type Descriptor for unions, generics and callable signatures.
- Diagnostic code namespace.

## Milestone P4.2 — Built-in Nodes and Semantic Lowering

**Exit gate:** MVP Node families lower into semantically correct IR, with positive and negative tests.

| ID | Priority | Task | Dependencies | Acceptance |
|---|---|---|---|---|
| P4-013 | P0 | Constants: None/bool/int/float/str/bytes | P4-010 | Python literals and escaping preserved |
| P4-014 | P0 | Set/Get Variable and lexical scope | P4-011,P4-013 | Rebinding across runtime types allowed |
| P4-015 | P0 | Unary/binary arithmetic and comparison | P4-013 | Python operator semantics preserved |
| P4-016 | P0 | Boolean operations and truth-value Branch | P4-015 | Only selected branch executes |
| P4-017 | P0 | Sequence, Start and End semantics | P4-006,P4-010 | Explicit order; no canvas-position ordering |
| P4-018 | P0 | If/Branch structured region | P4-016,P4-017 | Nested branches and both paths tested |
| P4-019 | P0 | For Each, While, Break and Continue | P4-018 | Iteration, early exit and timeout tested |
| P4-020 | P0 | Function Definition, Call and Return | P4-011,P4-017 | Parameters/defaults/return/fall-through correct |
| P4-021 | P0 | Project Import and function-reference resolution | P4-020 | No import during compile/preview |
| P4-022 | P0 | Print and interactive Input | P4-017 | stdout/input events modeled |
| P4-023 | P0 | Try/Except/Else/Finally and Raise | P4-018,P4-020 | Exception and finally paths match Python |
| P4-024 | P0 | List/tuple/dict, indexing and common operations | P4-013,P4-015 | Container behavior and errors preserved |
| P4-025 | P0 | Optional static advisory diagnostics | P4-004,P4-007 | Annotation mismatch warns; does not block default mode |
| P4-026 | P1 | *args/**kwargs, set and richer built-ins | P4-020,P4-024 | Signature/container tests pass |

## Milestone P4.3 — Python AST Generator and Code Ownership

**Exit gate:** deterministic source, trustworthy source maps and safe regeneration.

| ID | Priority | Task | Dependencies | Acceptance |
|---|---|---|---|---|
| P4-027 | P0 | Implement IR-to-Python AST lowering | P4-009,P4-013…P4-024 | AST shape tests for every statement/expression |
| P4-028 | P0 | AST compile/syntax validation without execution | P4-027 | Invalid AST/source blocks output |
| P4-029 | P0 | Deterministic naming and import ordering | P4-027 | Same input/version yields byte-identical source |
| P4-030 | P0 | Deterministic source emitter/formatter integration | P4-028,P4-029 | Valid formatted source and controlled line endings |
| P4-031 | P0 | Graph/IR-to-source mapping | P4-027,P4-030 | Every emitted statement maps to origin Node/IR ID |
| P4-032 | P0 | Generation manifest and content hashes | ADR-016 | Manifest validates graph/generator/node versions |
| P4-033 | P0 | Blueprint-first output path and atomic writes | P4-032 | Artifacts stay in managed directory |
| P4-034 | P0 | Detect manual edits to generated output | P4-032,P4-033 | Hash mismatch blocks silent overwrite |
| P4-035 | P0 | Code Preview, diagnostics and diff | P4-030…P4-034 | Preview has no disk side effects; overwrite confirmed |
| P4-036 | P1 | Explicit bridge into handwritten Hybrid documents | P4-035 | Diff preview and confirmation; manual code survives |

## Milestone P4.4 — Environment and Runtime Worker

**Exit gate:** worker runs separately, GUI remains responsive, and lifecycle is reliable.

| ID | Priority | Task | Dependencies | Acceptance |
|---|---|---|---|---|
| P4-037 | P0 | Define Run Configuration schema | P4-001 | Versioned config and secret references |
| P4-038 | P0 | Resolve interpreter / project .venv / uv environment | P4-037 | Windows/Linux interpreter tests |
| P4-039 | P0 | Define versioned JSONL worker protocol | ADR-017 | Protocol schema and malformed-message tests |
| P4-040 | P0 | Worker bootstrap using selected interpreter | P4-038,P4-039 | Deterministic startup and exit |
| P4-041 | P0 | Asynchronous ExecutionSupervisor | P4-040 | GUI thread never blocks |
| P4-042 | P0 | Stream stdout/stderr and bound output | P4-039,P4-041 | Streams distinct; truncation explicit |
| P4-043 | P0 | Interactive input request/response | P4-039,P4-042 | input() never deadlocks GUI/supervisor |
| P4-044 | P0 | Stop, timeout and process-tree cleanup | P4-041 | No orphan process after Stop/timeout/close |
| P4-045 | P0 | Structured RunResult and traceback parser | P4-041,P4-042 | Exit code, duration, traceback and state correct |
| P4-046 | P0 | Map traceback frames to source map and Node IDs | P4-031,P4-045 | Click traceback selects exact source Node |
| P4-047 | P0 | Trust warning and secret redaction | ADR-017,P4-037 | No secrets in logs/manifests; explicit Run |
| P4-048 | P1 | Hardened OS-level isolation investigation | P4-047 | Separate threat model; no unsupported sandbox claim |

## Milestone P4.5 — IDE Integration and End-to-End Acceptance

**Exit gate:** acceptance projects generate/run without handwritten edits and CI passes.

| ID | Priority | Task | Dependencies | Acceptance |
|---|---|---|---|---|
| P4-049 | P0 | Problems panel integration | P4-005,P4-007 | Click diagnostic selects Node/pin |
| P4-050 | P0 | Code Preview / Generate UI | P4-035 | Preview/diff/Generate lifecycle |
| P4-051 | P0 | Run Configuration UI | P4-037,P4-038 | Configuration persists safely |
| P4-052 | P0 | Console and Run History UI | P4-042,P4-045 | Streams/status/exit/duration visible |
| P4-053 | P0 | Run/Stop and document hash pinning | P4-041 | Active run uses immutable Graph snapshot |
| P4-054 | P0 | Calculator acceptance project | P4-049…P4-053 | Expected and boundary outputs pass |
| P4-055 | P0 | Number Guessing acceptance project | P4-054 | Loop/branch/input/stop pass |
| P4-056 | P0 | Student Grade Manager acceptance project | P4-054 | Containers/functions/iteration pass |
| P4-057 | P0 | Multi-Module acceptance project | P4-021,P4-054 | Project imports/function calls pass |
| P4-058 | P0 | File Processing acceptance project | P4-023,P4-024,P4-054 | File and exception behavior pass |
| P4-059 | P0 | Windows/Linux CI and E2E smoke | All P4 P0 | Same semantics and lifecycle on both |
| P4-060 | P0 | User/developer docs and completion review | P4-059 | Docs, ADRs, roadmap and behavior agree |

## Cross-cutting quality gates

Every milestone includes:
- unit tests for compiler/runtime logic;
- integration tests at package boundaries;
- no PySide6 dependency inside Graph/IR/compiler semantics;
- deterministic fixtures and stable IDs;
- negative tests for unsupported behavior;
- Ruff format/lint and lockfile checks;
- Windows and Ubuntu CI;
- no silent overwrite or dependency installation;
- dependency/license review before adoption.

## Deferred backlog

- P4-D01: async/await and concurrent graph scheduling.
- P4-D02: step debugger and live variable watch.
- P4-D03: class/method definitions as first-class constructs.
- P4-D04: decorator/context-manager/generator nodes.
- P4-D05: multiple language backends.
- P4-D06: arbitrary Python snippet nodes.
- P4-D07: hardened sandbox/container integration.
- P4-D08: plugin-provided executable Node Definitions.

Do not pull deferred tasks into MVP without an explicit scope decision.
