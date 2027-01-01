# Phase 4 — Python Engine & Code Generation Specification

- **Document ID:** SHSB-P4-SPEC-001
- **Status:** Draft for architecture review. Implementation is blocked until Phase 4.1 contracts are approved.
- **Baseline:** Phase 3 / 3.1 Graph Engine and Hybrid IDE
- **Python target:** Python 3.12+, matching the current project metadata
- **Scope:** Graph validation, semantic IR, Python AST generation, generated-code ownership and worker-process execution.

## Implementation status

The current `feat/phase-4-1-contracts-ir` branch implements an initial P4.1 contract slice:
- versioned Node/Pin Definitions, registry and JSON serialization;
- built-in Start, Literal, Print and End definitions;
- Type Descriptor and stable Diagnostic models;
- initial semantic validation (linear execution only);
- initial versioned IR, validation and deterministic JSON serialization;
- deterministic Graph-to-IR lowering for Start → Print* → End with Literal values;
- lexical module/function SymbolTable.

The current vertical slice passed CI on Windows and Ubuntu at commit `c2ea5421f3f7268c0d66ff830b44962cabe39d78`: lockfile, Ruff format/lint, 106 pytest tests per OS, and the existing Canvas smoke test.

This is not yet the whole P4.1 exit gate. Branch/loop/join semantics, data produced by effect nodes and integration of SymbolTable into a wider variable/function Graph language remain open. Python AST generation and worker execution have not started.

## 1. Purpose

Phase 4 turns SH-SB from a graph editor into a visual Python development environment. A user must be able to build a supported program in Blueprint, validate it, preview deterministic Python source, generate it without damaging handwritten code, execute it outside the GUI process, and navigate runtime failures back to the responsible Blueprint node.

This document is the implementation contract. It does not attempt to define the later UI Designer, Plugin SDK, AI/ML integrations or a general Python decompiler.

## 2. Current baseline and constraints

Phase 3.1 currently provides:
- a Qt-independent graph model with nodes, pins, connections, groups, commands and JSON persistence;
- separate execution and data pin families;
- Python-dynamic data connections: annotations do not prevent data-to-data connections;
- a Code/Blueprint document session and AST-based project symbol discovery;
- JSON graph backup and a non-executable Python snapshot format;
- empty package foundations for the code generator and runtime.

The current graph model is a persistence/editing model, not yet an executable language model. Phase 4 must add semantic contracts without coupling the compiler to PySide6 or making the renderer the source of truth.

### 2.1 Invariants carried forward

1. Graph, node, pin and connection IDs remain stable across save/load and compilation.
2. A data pin can connect to another data pin regardless of its annotation.
3. An execution pin can connect only to an execution pin. Execution/data mixing is always invalid.
4. Python annotations are metadata and diagnostics hints by default, not implicit casts or hard connection rules.
5. Project source is parsed, not imported or executed, during indexing and compilation.
6. Preview and compilation never execute generated code.
7. Existing handwritten Python files are never silently overwritten by generation.
8. Compiler and runtime core remain independent of Qt widgets.

## 3. Goals

Phase 4 must deliver:
- a versioned Node Definition and Node Registry contract;
- graph semantic validation and diagnostics tied to node/pin IDs;
- a stable, serializable and versioned Intermediate Representation (IR);
- Python AST generation from IR, not direct string concatenation from Graph;
- deterministic output and source mapping from generated Python back to Graph nodes;
- an explicit generated-code ownership policy;
- run configuration and Python environment resolution;
- a worker process separate from the desktop process;
- streaming stdout/stderr, optional interactive stdin, cancellation, timeout and process cleanup;
- structured execution results and tracebacks navigable to Blueprint nodes;
- automated tests and end-to-end samples on Windows and Linux.

## 4. Non-goals for the MVP

Explicitly deferred:
- arbitrary Python-to-Blueprint decompilation or complete round-trip;
- unrestricted raw Python snippets as executable nodes;
- arbitrary asynchronous/concurrent graph scheduling;
- parallel or distributed execution;
- full interactive debugger with Step Into/Over/Out and variable watches;
- static type checking equivalent to mypy or pyright;
- guarantees of sandboxing for untrusted Python;
- UI Designer, Plugin SDK/Manager, AI/ML node packs, Docker and Git integration;
- automatic dependency installation during Preview or Run;
- multiple concurrent runs for one graph unless separately designed and tested.

## 5. Architecture and pipeline

The normative pipeline is:

~~~text
Versioned Graph Document
        |
        v
Structural Graph Validation
        |
        v
Semantic Analysis + Node Registry Resolution
        |
        v
Structured IR (versioned, Qt-independent)
        |
        v
IR Validation / Lowering
        |
        v
Python AST Construction
        |
        v
AST Compile Check (never exec)
        |
        v
Deterministic Python Source + Source Map
        |
        +------> Preview / Diff (no execution, no file mutation)
        |
        +------> Explicit Generate (managed artifact)
        |
        +------> Explicit Run -> Supervisor -> Worker Process
~~~

Each boundary has a typed input/output contract and independent tests. A failed stage must not leave partial files or start a worker.

### 5.1 Package responsibilities

| Package | Responsibility |
|---|---|
| shsb.core | Persisted Graph domain and graph schema |
| shsb.nodes | Built-in Node Definitions and registry contracts |
| shsb.compiler | Semantic analysis, symbol tables, Graph-to-IR lowering and diagnostics |
| shsb.ir | Versioned IR structures and validators |
| shsb.codegen | IR-to-Python-AST and deterministic source generation |
| shsb.runtime | Run configuration, supervisor, worker protocol and execution records |
| shsb.integrations | Python interpreter and uv environment adapters |
| shsb.desktop | Preview, Problems, Run controls, Console and node navigation |

The exact package split is a Phase 4.1 deliverable. Compiler semantics must not live inside canvas.py, graphics items or Qt signals.

## 6. Node Definition and Registry

A persisted Node instance references a stable definition; it does not serialize executable Python handler code.

Every Node Definition describes:
- stable namespaced type ID, e.g. shsb.flow.branch;
- definition version and migration policy;
- display name, category, description and localization keys;
- input/output pin specifications with stable pin IDs;
- pin family: execution or data;
- Python annotation / Type Descriptor (advisory unless a diagnostic says otherwise);
- required/optional status, default value and variadic behavior;
- purity/effect category;
- validation and semantic-lowering handler contracts;
- UI metadata that does not affect compilation;
- minimum SH-SB engine version and capability flags.

### 6.1 Stable identity rules

- node_id identifies an instance; type_id identifies its definition.
- Pin IDs are stable within a Node Definition version. Display labels may change without breaking connections.
- Changing pin family, requiredness or semantic meaning requires a definition version increment and migration.
- Unknown definitions remain visible in the editor but block compilation with a diagnostic. They are never silently dropped.
- A Graph snapshot must not contain arbitrary import paths or callable references that execute during deserialization.

### 6.2 Purity and effects

Every built-in Node is declared as one of:

- **Pure expression:** computes a value when a downstream expression needs it; no side effects.
- **Effect statement:** performs an operation (assignment, print, file I/O, mutation, input, raise) and is reached through execution flow.
- **Control-flow region:** introduces structured execution paths (branch, loop, try/except/finally, function body).

Each definition states when outputs are evaluated and whether evaluation can repeat. Side-effecting nodes must never run merely because a data output is connected.

## 7. Graph execution semantics

The compiler treats Graph as declarative input. It rejects ambiguous control flow instead of inventing an order.

### 7.1 Entry points and sequence

- A top-level executable module has one explicit entry point.
- Normal effect nodes have one execution continuation unless their definition declares named branches.
- Sequence defines explicit ordered execution. Canvas position never determines order.
- Multiple incoming execution edges are invalid unless an explicit Join/Merge definition defines semantics.
- Disconnected pure nodes are ignored if unused. Disconnected effect nodes produce a warning or error according to a documented rule.
- Traversal, generated names and imports are deterministic and never depend on scene order or dictionary iteration.

### 7.2 Cycles

- Arbitrary execution cycles are invalid.
- Loops are explicit structured Loop nodes/regions, not arbitrary connection cycles.
- Arbitrary data-dependency cycles are invalid in the MVP.
- Loop-carried state requires an explicit contract; it must not be inferred from a cycle.
- Diagnostics identify the exact nodes/edges forming a cycle.

### 7.3 Data evaluation

- Data connections form expression dependencies.
- A data input has one source in the MVP. Multiple sources require an explicit aggregate node or later variadic-pin contract.
- Unconnected optional inputs use the declared Python default. Required unconnected inputs are errors.
- Pure outputs lower to expressions.
- Effect-node outputs may be read only after the effect executes and must be represented explicitly in IR.
- Pure-node evaluation is deterministic and side-effect-free. Caching is an optimization, not a semantic requirement.

### 7.4 Python variable semantics

- Variables have lexical scopes, not implicit canvas-wide global scope.
- Set Variable creates/updates a binding in the current scope according to an explicit declaration rule.
- Get Variable resolves the nearest enclosing binding; unresolved names are diagnostics.
- Rebinding to another Python runtime type is allowed.
- Branch/loop name binding follows Python rules.
- Function locals are local to the function. global/nonlocal are deferred unless explicit nodes are designed.

### 7.5 Conditions and loops

- Branch uses Python truth-value testing and exposes exactly True and False execution outputs.
- For Each evaluates a Python iterable, binds an iteration variable in the loop scope and exposes Body and Completed outputs.
- While reevaluates its condition before each iteration and exposes Body and Completed outputs.
- Break and Continue are valid only inside the nearest loop.
- Return is valid only inside a function and terminates that function.
- Infinite loops are possible; timeout and Stop are runtime requirements. The compiler does not claim to prove termination.

### 7.6 Functions and modules

- Function Definition creates a lexical function scope and deterministic Python name.
- MVP parameters: positional-or-keyword, keyword-only, required/defaulted and annotated parameters.
- *args/**kwargs may follow after basic call semantics pass.
- Return produces a value or None. Fall-through behavior is explicitly defined.
- Function Call resolves a local function or trusted project reference by stable symbol identity and validated module path.
- Cross-file references do not import modules during compile or preview.
- Imports are generated as AST Import/ImportFrom nodes from validated names.
- Circular project module imports produce diagnostics; full import-cycle resolution is not an MVP promise.

### 7.7 Exceptions

MVP exception structure is a Try region with ordered Except handlers, optional Else and Finally regions, plus Raise.

- Except handlers may target a built-in or project-resolvable exception type.
- Bare except must be explicit and should generate a warning.
- Finally follows Python semantics for normal completion, return and exception paths.
- Unhandled exceptions are reported through worker tracebacks.
- Exception routes cannot be mixed with normal execution edges; use explicit region ports.

## 8. Type Descriptors and diagnostics

Python runtime is dynamic. Phase 4 preserves that behavior.

### 8.1 Type metadata

Use a structured Type Descriptor rather than unstructured strings. It must represent:
- Any, None, bool, int, float, str, bytes and Path;
- generic containers: list, dict, tuple and set;
- unions and optional values;
- callable signatures;
- project-defined classes and aliases;
- external/extension types by namespaced ID (future Tensor/DataFrame types).

Exact serialized shape and migration rules are Phase 4.1 deliverables.

### 8.2 Connection and diagnostic policy

- Data-to-data compatibility is dynamic and permissive.
- Annotation mismatch is not a connection error and triggers no implicit cast.
- Static analysis may warn when a known operation is likely to fail (e.g. adding a string to an integer).
- Optional Strict Diagnostics may promote selected warnings, but cannot change runtime semantics or silently rewrite values.
- Runtime type errors remain Python exceptions mapped to their originating node.
- Execution/data family mismatch remains a hard graph error.

## 9. Intermediate Representation

Graph is not translated directly into Python strings. IR is the stable, Qt-independent semantic contract.

### 9.1 Required structures

- ModuleIR: module ID, imports, module body, functions, entry point, source Graph ID and schema versions.
- FunctionIR: symbol ID, generated name, parameters, return annotation metadata, scope and body.
- BlockIR: ordered statements and explicit block identity.
- StatementIR: assignment, expression statement, print/input, if, for, while, try, raise, return, break, continue and pass.
- ExpressionIR: constants, variable loads, unary/binary/boolean operations, comparisons, calls, attribute access, indexing, list/dict/tuple construction and conditional expressions where supported.
- ImportIR: validated module and imported names.
- SymbolIR: symbol ID, source node ID, scope ID, name, kind and annotation.
- SourceOrigin: Graph ID, Node ID, optional Pin ID, IR element ID and source document path.
- Diagnostic: stable code, severity, message, node IDs, pin/edge IDs, source span, remediation and related diagnostics.
- IRVersion: explicit version independent of Graph schema and generator version.

### 9.2 IR requirements

- IR objects are immutable after validation/lowering where practical.
- IR serialization is deterministic and versioned for fixtures/debugging; it is not the canonical user project document.
- Every statement/expression has a stable IR ID and origin.
- Validators enforce parent/child structure, scope resolution, legal control-flow placement and valid expressions.
- Graph and IR schema versions are separate.
- No Qt classes, graphics coordinates or widget references appear in IR.
- IR construction and validation never execute code.

### 9.3 Structured IR, not SSA, for MVP

The MVP uses structured statement/expression IR that maps naturally to Python constructs. It is not an SSA compiler and does not require phi nodes. A future optimizer or alternate backend may add a separate lowering stage.

## 10. Python AST and generation

### 10.1 Required pipeline

1. Resolve Node Definitions and validate Graph.
2. Lower reachable Graph into IR.
3. Validate symbols, scopes and control flow.
4. Lower IR into Python AST nodes.
5. Apply deterministic naming, ordering and source-origin tracking.
6. Call ast.fix_missing_locations.
7. Use compile(ast_tree, filename, "exec") only as a syntax/compile check; never call exec in the desktop process.
8. Render source with the supported AST unparser and formatter policy.
9. Re-parse/compile-check emitted source.
10. Produce source map and generation manifest.

### 10.2 Determinism

For identical Graph, Node Definition versions, compiler version and target Python:
- source bytes are stable;
- names and import ordering are stable;
- no timestamps, random IDs or machine-specific absolute paths appear in generated source;
- ordering is explicit;
- line endings follow project policy;
- external timestamps are excluded from content hashes and generated source.

### 10.3 Generator errors

Unsupported nodes, invalid graph/scope, unresolved symbols and invalid AST block generation with actionable diagnostics. No placeholder code is emitted silently.

## 11. Generated-code ownership

Two document modes are supported without ambiguity.

### 11.1 Blueprint-first

- Graph is the source of truth.
- Generated Python is stored in a managed project directory; proposed default is .shsb/generated/.
- Generated code is never mixed into arbitrary handwritten modules by default.
- A manifest records Graph ID/hash, schema version, Node Definition versions, compiler version, target Python version, source hash and source-map location.
- A source map links generated file/line/column ranges to Graph, Node and IR IDs.
- Exact path/layout is approved in ADR-016 before implementation.

### 11.2 Code-first / Hybrid

- Existing handwritten Python remains authoritative.
- Blueprint sidecars do not claim to model arbitrary Python syntax.
- Phase 4 never overwrites an existing source file during Generate.
- Explicit bridge into handwritten code requires preview/diff and confirmation.
- Existing managed-block safeguards remain.
- Full Code-to-Graph round-trip is out of scope.

### 11.3 Regeneration and manual edits

- Preview is read-only.
- Generate is explicit and atomic.
- If generated artifact matches manifest hash, regeneration may replace it atomically.
- If manually edited, regeneration stops and offers diff, export to new path or explicit confirmed overwrite.
- Source, manifest and source map are staged and committed as one recoverable operation.
- Generated output is visually and programmatically distinguishable from handwritten source.

## 12. Run Configuration and Python Environment

Each runnable graph/project needs a versioned Run Configuration:
- configuration ID/name;
- target Python interpreter path;
- project working directory;
- entry-point graph/module;
- command-line arguments;
- environment variables;
- timeout/output limits;
- optional environment identity/lockfile hash;
- run mode.

### 12.1 Environment policy

- Discover project .venv and uv-managed environment where possible.
- Allow explicit interpreter selection.
- Do not silently install, upgrade or resolve packages during Preview or Run.
- Dependency installation is a separate explicit user action.
- Store non-secret configuration in project metadata.
- Never store secret values in graph/config/manifest/logs; support environment variable references and redaction.
- Fail clearly if interpreter/environment is unavailable.
- Exact uv adapter behavior is an implementation spike in Phase 4.1.

## 13. Runtime and worker process

### 13.1 Process boundary

- Desktop supervises a separate OS worker process per run.
- Generated Python is never executed with exec inside GUI process.
- Worker uses the configured project interpreter.
- Worker bootstrap is packaged with SH-SB and need not require SH-SB installed into the project environment.
- ExecutionSupervisor is asynchronous; GUI thread never waits synchronously for completion.
- Worker output and lifecycle are controlled by a versioned protocol.

### 13.2 Worker protocol

MVP uses versioned JSON Lines over worker stdin/stdout:
- frames include protocol version, run ID, message type and correlation ID when needed;
- events include started, stdout, stderr, input-request, diagnostic, completed and failed;
- commands include input-response, cancel and shutdown;
- user stdout/stderr are captured and emitted as typed protocol events, never confused with protocol frames;
- malformed, oversized or out-of-sequence messages terminate with a protocol diagnostic;
- message size and output buffers are bounded.

Input uses request IDs so the supervisor can respond while GUI remains responsive. If interactive input is not implemented initially, input() fails clearly rather than deadlocking.

### 13.3 Lifecycle and result

States:

~~~text
QUEUED -> STARTING -> RUNNING -> CANCELLING -> SUCCEEDED | FAILED | CANCELLED | TIMED_OUT
~~~

Each run returns run/config IDs, start/end/duration, exit code, stdout/stderr summaries and truncation flag, structured diagnostics, traceback frames, mapped Graph/Node origins and terminal status.

### 13.4 Stop, timeout and process cleanup

- Stop requests cooperative cancellation first.
- After a grace period, terminate worker.
- If worker spawned children, terminate the process tree through platform adapters (Windows process-tree/Job Object strategy; POSIX process group/session).
- Cleanup after normal exit, crash, timeout, Stop and application close.
- Do not claim already-performed side effects are rolled back.
- Timeout uses monotonic clock.
- MVP permits one active run per graph/document.

## 14. Execution security

**Process isolation is not a sandbox.** A worker running as the user can access files, network and credentials available to that account.

MVP guarantees:
- explicit Run action and trust warning for untrusted projects;
- visible interpreter and working directory;
- no automatic elevation or dependency installation;
- secret redaction;
- bounded protocol/output and timeout handling;
- process cleanup where platform support allows;
- no claim of filesystem/network/memory sandboxing.

Optional hardened isolation needs a separate threat model, OS implementation and acceptance suite. Do not label ordinary worker execution as Sandbox.

## 15. Diagnostics and UI integration

Phase 4 desktop integration provides:
- Problems list with severity, stable code and remediation;
- diagnostic click selects originating Node/pin/edge;
- Code Preview with syntax highlighting;
- generation diff and explicit Generate/Overwrite;
- Run/Stop and selected Run Configuration;
- Console with separate stdout/stderr, timestamps and truncation notice;
- run history with status, exit code and duration;
- traceback navigation to generated line and source Node;
- distinct compile, runtime, cancellation, timeout and protocol states.

Canvas remains editable during runs. A run pins the Graph hash used at start; later edits do not alter an in-progress execution.

## 16. Acceptance projects

All must be generated and run without manually editing generated Python.

| Project | Concepts | Required assertion |
|---|---|---|
| Calculator | values, arithmetic, input/output, branch | expected result for normal and boundary inputs |
| Number Guessing | variable rebinding, While, Branch, Break, Input | win/quit paths; bounded test execution |
| Student Grade Manager | List, For Each, Function, Return, comparisons | deterministic expected summary |
| Multi-Module App | imports, project references, functions | correct resolution and output |
| File Processing Tool | Path, file operations, Try/Except/Finally, Raise | expected files/results and clean errors |

### 16.1 Additional test requirements

- every built-in Node Definition has schema/lowering/generator tests;
- Graph-to-IR fixtures are deterministic;
- validators catch unresolved symbols and illegal control flow;
- Python output parses/compiles on supported interpreters;
- output is deterministic across repeated generation;
- regeneration preserves handwritten files and detects edited generated files;
- source maps navigate representative failures to exact Nodes;
- worker never blocks GUI;
- streams remain distinct;
- Stop, timeout, crash and close cleanup are tested;
- malformed/oversized protocol messages are rejected;
- environment resolution works on Windows and Linux;
- secrets are absent from logs/manifests.

## 17. Definition of Done

Phase 4 is complete only when:
1. Phase 4.1 semantic and IR contracts are accepted/versioned.
2. Every MVP Node has explicit semantics and positive/negative tests.
3. Graph-to-IR validation reports actionable node-linked diagnostics.
4. IR-to-AST is deterministic and produces valid Python.
5. Generated-code ownership and regeneration safeguards pass.
6. Source mapping navigates traceback to the correct Node.
7. Worker lifecycle passes Windows/Linux tests including Stop, timeout, crash and cleanup.
8. Run Configuration selects the intended interpreter without implicit dependency installation.
9. All five acceptance projects generate and run with expected output.
10. GUI remains responsive during long runs.
11. Documentation, ADRs, changelog and roadmap match implementation.
12. No unresolved P0/P1 data-loss, code-overwrite, process-leak or incorrect-execution issue remains.

## 18. Deferred extensions

After MVP: async/await, generators, decorators, context managers, classes/methods as first-class graph constructs, richer containers, step debugger, live variable watches, profiling, optimization, multi-backend generation, plugin-provided Nodes and hardened sandboxing. Each requires a separate contract and acceptance tests.
