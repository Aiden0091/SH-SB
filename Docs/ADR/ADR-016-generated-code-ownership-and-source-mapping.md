# ADR-016 — Generated Code Ownership and Source Mapping

- **Status:** Proposed
- **Date:** 2027-01-01
- **Scope:** Code generation, output paths, regeneration, handwritten source and traceback navigation

## Context

Phase 3.1 supports both Blueprint sidecars for Python documents and handwritten Python files. A generator that writes into an existing source file can destroy code or comments, especially when using AST unparse. A generated file that is manually edited also creates ambiguity on the next Generate operation.

Traceback-to-Node navigation additionally requires a persistent relationship between generated source locations and originating Graph elements.

## Decision proposed

### Blueprint-first output

- Graph is the source of truth for Blueprint-first generation.
- Generated modules live in a managed project directory; proposed default: .shsb/generated/.
- Do not write generated code into arbitrary handwritten files by default.
- Store a versioned generation manifest with Graph ID/hash, Graph schema version, Node Definition versions, compiler version, target Python version, source hash and source-map path.
- Store a source-map sidecar linking generated file/line/column ranges to Graph ID, Node ID, IR element ID and optional pin ID.
- Exact path/layout is approved in ADR-016 before implementation.

### Code-first / Hybrid output

- Existing handwritten source remains authoritative.
- Blueprint sidecars do not claim to model arbitrary Python syntax.
- Phase 4 must not overwrite an existing source file during Generate.
- Any explicit bridge into a handwritten file uses preview/diff, a managed region and user confirmation.
- Existing managed-block safeguards remain.
- Full Code-to-Graph round-trip is out of scope.

### Regeneration safety

- Preview is read-only.
- Generate is explicit and atomic.
- If the existing generated artifact matches its manifest hash, it may be replaced atomically.
- If manually edited, regeneration stops and offers diff, export to new path or explicit confirmed overwrite.
- Source, manifest and source map are staged and committed as one recoverable operation. If atomic multi-file replacement is unavailable, use staged writes plus rollback/commit marker.
- Never silently delete handwritten regions.

### Source mapping

Every generated statement/expression that can produce a runtime failure should carry an origin mapping where feasible. Traceback navigation follows:

**Generated File + Line → Source Map → IR Element → Graph ID + Node ID**

Mapping must come from deterministic emission/AST origin information, not fuzzy text search or display names. Missing mapping is reported as unavailable, never mapped to a guessed node.

## Consequences

- Generated code and handwritten source remain clearly separated.
- Diff and hash checks prevent accidental loss of manual edits.
- Generated output is portable and inspectable.
- Source maps become versioned artifacts and must be regenerated with source.
- Project backup and cleanup must treat generated artifacts/manifests/maps consistently.

## Alternatives considered

1. **Insert all generated code into user source:** rejected as default because it risks comments, formatting and manual code.
2. **Overwrite generated output without checking hashes:** rejected because manual edits would be lost.
3. **Infer Node origin from traceback text:** rejected as unreliable.
4. **Store only absolute local source paths:** rejected because it harms portability and leaks machine-specific paths.

## Acceptance checks

- Generate never changes handwritten files unless the user explicitly applies a reviewed bridge.
- Repeated generation from the same input is deterministic.
- Modified generated file is detected by hash.
- Source map navigates representative runtime exceptions to the exact originating node.
- Moving a project does not invalidate relative source-map paths.
