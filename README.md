# SH-SB

SH-SB is a modular desktop development environment built with Python 3.12+ and PySide6.
Its long-term direction is a shared visual canvas for software engineering, AI engineering,
data science and machine-learning workflows.

## Current scope

- Cross-platform Qt desktop shell for Windows and Linux.
- Workspace tabs with a shared graph-canvas editor.
- Typed graph nodes, pins and connections with validation.
- Graph JSON persistence and command-based undo/redo.
- Initial light/dark themes and Persian/English UI direction support.

## Roadmap

- Phase 1 — Foundation: packaging, development tooling, tests and CI.
- Phase 2 — Desktop Shell: workspace, dock panels, themes and localization.
- Phase 3 — Unified Canvas & Graph Engine: node rendering, connections, editing,
  serialization, validation, grouping and undo/redo.
- Phase 4 — Python Engine & Code Generation: planned; not included in this release.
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
