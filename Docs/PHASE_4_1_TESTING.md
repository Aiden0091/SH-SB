# Phase 4.1 — Test Guide (Windows / PowerShell)

This branch adds the first compiler-front-end contracts and Graph-to-IR vertical slice. It does not yet generate or execute Python.

## Verified CI baseline

- Branch head tested: `c2ea5421f3f7268c0d66ff830b44962cabe39d78`
- Windows / Python 3.12: lockfile, Ruff format, Ruff lint, 106 pytest tests and Canvas smoke test PASS.
- Ubuntu / Python 3.12: lockfile, Ruff format, Ruff lint, 106 pytest tests and Canvas smoke test PASS.
- Run: https://github.com/Aiden0091/SH-SB/actions/runs/53179735445

## 1. Get the branch

If the Phase 3.1 base is already local:

```powershell
git fetch origin
git switch --track -c feat/phase-4-1-contracts-ir origin/feat/phase-4-1-contracts-ir
```

If the local branch already exists:

```powershell
git switch feat/phase-4-1-contracts-ir
git pull --ff-only origin feat/phase-4-1-contracts-ir
```

The Phase 4.1 branch is stacked on `feat/phase-3-1-clean-main`. It is not based directly on `main` while PR #4 remains unmerged.

## 2. Static checks

```powershell
uv lock --check
uv run ruff format --check .
uv run ruff check .
```

## 3. Phase 4.1 unit tests

```powershell
uv run pytest -ra tests/test_phase4_1_types_registry.py
uv run pytest -ra tests/test_phase4_1_semantics.py
uv run pytest -ra tests/test_phase4_1_symbols.py
uv run pytest -ra tests/test_phase4_1_ir.py
```

Then run the complete suite:

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
uv run pytest -ra
Remove-Item Env:QT_QPA_PLATFORM -ErrorAction SilentlyContinue
```

## 4. What the tests should prove

- Type Descriptors serialize/deserialize nested generic, union and callable metadata without importing types.
- Node Definitions and the Registry preserve stable IDs/versions and reject duplicates, unsupported schemas and invalid pin/config contracts.
- Graph validation rejects unknown Nodes, missing entry/end points, unconnected required data inputs, execution/data mixing, multiple input sources, execution fan-out and cycles.
- Python-style lexical scopes resolve nearest bindings, permit shadowing and reject duplicate declarations in the same scope.
- Graph → IR lowers a deterministic linear sequence: Start → Print* → End; each Print reads a JSON Literal and retains its originating Node ID.
- IR JSON is deterministic, versioned and validated; invalid origins and non-JSON literal payloads are rejected.
- Compiler/IR packages do not import Qt widgets.

## 5. Supported boundary in this milestone

The current lowerer supports only:
- one Start;
- zero or more Print effect nodes in one linear execution chain;
- each Print connected to one Literal data source;
- one reachable End.

Branch, Loop, Sequence with multiple branches, Set/Get Variable Nodes, arithmetic, functions, imports, exceptions, Python AST generation and Runtime execution are not in P4.1.

An unsupported semantic shape must produce a diagnostic; it must not silently generate placeholder behavior.

## 6. Report

Please send:
- the output of the four test commands and full `pytest -ra`;
- any traceback with the failing test name;
- whether `uv lock --check`, Ruff format and Ruff lint pass.

No GUI manual test is needed for P4.1: this milestone is a Qt-independent compiler/domain foundation. Desktop integration begins after the semantic contracts are accepted.
