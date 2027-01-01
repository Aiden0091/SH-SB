# SH-SB UI Stack Evaluation (Experimental)

> This directory is an isolated evaluation spike. It is not part of the SH-SB runtime package
> and does not change \`pyproject.toml\`, \`uv.lock\`, or the MIT project license.

## Approved evaluation scope

- Evaluate NodeGraphQt for a richer Qt node-canvas view.
- Evaluate QTMonaco for a VS Code-class source editor.
- Keep SH-SB's project license MIT.
- Do not copy, vendor, or integrate third-party source code without a separate approval.

## Candidate findings

### NodeGraphQt: published wheel vs. upstream source snapshot

- Upstream project license: MIT.
- The published PyPI `0.6.44` artifact fails to import on Python 3.12 because `NodeGraphQt.base.menu` imports the removed `distutils.version.LooseVersion`. This was reproduced on both Windows and Ubuntu.
- The upstream repository's current main commit `db8a1d1885a7e784af8b9bf2590c03454eb4d0f2` (2026-03-11) uses `packaging.version.Version` instead. The evaluation workflow pins that exact source commit; it does not modify or vendor source code.
- Packaging depends on \`Qt.py>=1.4.1\`; its setup metadata still describes PySide2.
- The upstream Qt binding issue documents a working PySide6 basic-example run, but PySide6 is not a formal package extra or strong compatibility guarantee.
- It provides graph search, custom nodes/ports, embedded value widgets, context menus, palette/property widgets, undo, grouping and JSON session save/load.
- NodeGraphQt owns a separate graph/session model. SH-SB must not replace \`shsb.core.graph\` or \`GraphStore\` with it. A production integration requires a tested adapter and a single source of truth.
- Execution-vs-data semantics are not first-class domain types; this spike uses labels and colors only. SH-SB would still own execution/data pin semantics and graph validation.

### QTMonaco 0.12.1

- Upstream project license: BSD-3-Clause. Monaco Editor itself is MIT; third-party dependency notices remain applicable.
- Python requirement: >=3.10. PySide6 is an optional extra (>=6.8).
- It embeds Monaco using \`QWebEngineView\` / \`QWebChannel\`, and depends on QtPy plus python-lsp-server.
- Its README lists macOS and Linux, not Windows.
- The default pylsp provider uses POSIX-specific APIs (\`select.poll\`, \`os.setsid\`, \`os.killpg\`, \`pass_fds\`, \`start_new_session\`). Direct use of that provider is not a valid cross-platform assumption for SH-SB.
- \`qtmonaco_probe.py\` tests the Monaco widget with an experiment-only process owner. This is an adapter feasibility check, not approval to integrate QTMonaco.

## Prototype commands

NodeGraphQt:

\`\`\`powershell
uv sync --group dev --locked
uv pip install "NodeGraphQt @ git+https://github.com/jchanvfx/NodeGraphQt.git@db8a1d1885a7e784af8b9bf2590c03454eb4d0f2"
$env:QT_PREFERRED_BINDING = "PySide6"
uv run --no-sync python experiments/ui_stack_eval/prototype_app.py
\`\`\`

QTMonaco:

\`\`\`powershell
uv pip install "qtmonaco[pyside6]==0.12.1"
$env:QT_API = "pyside6"
$env:QTWEBENGINE_DISABLE_SANDBOX = "1"
$env:QTWEBENGINE_CHROMIUM_FLAGS = "--disable-gpu --no-sandbox"
uv run --no-sync python experiments/ui_stack_eval/qtmonaco_probe.py
\`\`\`

## Decision gates before product integration

1. NodeGraphQt must pass Windows and Ubuntu runtime tests with the project's pinned PySide6.
2. NodeGraphQt session save/load and custom node/port data must round-trip without becoming the canonical SH-SB graph format.
3. The adapter must preserve stable SH-SB node, pin, connection and symbol IDs; undo/redo ownership must be unambiguous.
4. QTMonaco must pass bridge startup, editing, file URI, dirty state, close/reopen and LSP lifecycle tests on Windows and Ubuntu.
5. The QTMonaco portable LSP bridge must not monkey-patch upstream internals in production; either upstream adds a supported cross-platform provider hook or SH-SB owns a documented adapter boundary.
6. Third-party notices and all transitive licenses must be reviewed before packaging.

No candidate package is added to product runtime dependencies by this spike.


## CI quality gate

The isolated evaluation workflow runs Ruff formatting and lint checks before starting either candidate probe. The experiment branch keeps all third-party packages out of SH-SB's runtime dependency and lock files.
