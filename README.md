# SH-SB

SH-SB is a modular desktop development environment built with Python 3.12+ and PySide6.
Its long-term direction is a shared visual canvas for software engineering, AI engineering,
data science and machine-learning workflows.

## Current scope

- Cross-platform PySide6 desktop shell for Windows and Linux.
- Welcome page with recent projects, project actions and a multi-document workspace.
- Movable, floatable and closable docks with persistent window layout.
- Project Explorer with AST symbol indexing and basic file/folder operations.
- Paired Code / Blueprint tabs for Python project files.
- Blueprint nodes with separate execution-flow and typed data pins.
- Safe cross-file top-level function references and managed call scaffolding.
- JSON Blueprint backups and non-executable Python graph snapshots.
- Graph JSON persistence and command-based undo/redo.
- Dark/light themes and Persian/English layout direction support.

Phase 3.1 does not include executable graph code generation or graph runtime. Python snapshots preserve graph structure only; executable code generation belongs to Phase 4.

## Roadmap

- Phase 1 — Foundation: packaging, development tooling, tests and CI.
- Phase 2 — Desktop Shell: workspace, dock panels, themes and localization.
- Phase 3 — Unified Canvas & Graph Engine: implemented and merged to main.
- Phase 3.1 — Hybrid IDE / Blueprint Workspace: implementation and acceptance candidate; see `Docs/PHASE_3_1_HYBRID_IDE_BLUEPRINT.md`.
- Phase 4 — Python Engine & Code Generation: specification and engineering backlog drafted; implementation has not started.
  - [Phase 4 Technical Specification](Docs/PHASE_4_PYTHON_ENGINE_SPEC.md)
  - [Phase 4 Engineering Backlog](Docs/PHASE_4_BACKLOG.md)
  - [ADR-015: Compiler Pipeline and IR](Docs/ADR/ADR-015-compiler-pipeline-and-structured-ir.md)
  - [ADR-016: Generated Code and Source Mapping](Docs/ADR/ADR-016-generated-code-ownership-and-source-mapping.md)
  - [ADR-017: Worker Lifecycle and Security](Docs/ADR/ADR-017-execution-worker-lifecycle-and-security.md)
  - [ADR-018: Python Dynamic Types and Diagnostics](Docs/ADR/ADR-018-python-dynamic-types-and-static-diagnostics.md)
- Plugin SDK, plugin runtime, AI/ML integrations and external service adapters remain future work.

## Requirements

- Python 3.12 or newer
- uv
- Windows 10/11 or a supported Linux desktop

## Install and run

```bash
uv sync --group dev --locked
uv run shsb
```

For module-based execution:

```bash
uv run python -m shsb
```

## Development

```bash
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

On headless Linux, set QT_QPA_PLATFORM=offscreen when running UI tests.

## Architecture

The repository uses a modular monolith. Domain graph models and persistence live under
shsb.core; Qt presentation lives under shsb.desktop. The domain core does not import Qt.
The canvas is a presentation adapter over the graph model and command API.

See Docs/SH-SB_Master_Architecture_and_Roadmap_FA.md.

## Contributing

Use focused commits with imperative subjects, for example feat(canvas): add graph grouping.
Pull requests should explain the motivation, include tests, and report the commands executed.
Do not commit secrets, local environments or generated build artifacts.

## License

MIT. See LICENSE.

## Phase 3 verification

See [the Persian Phase 3 testing guide](Docs/PHASE_3_TESTING_FA.md) for terminal commands and
the manual desktop walkthrough. Run the 30-node / 50-connection graph and Qt-rendering smoke test with:

```bash
uv run python scripts/phase3_smoke.py
```


## Phase 4 planning status

The Phase 4 specification and backlog define the proposed compiler/IR, Node semantics, Python AST generation, generated-code ownership, source mapping and worker-runtime contracts. The four Phase 4 ADRs are **Proposed** and require architecture review before implementation. No Phase 4 engine or runtime code has been added yet.
