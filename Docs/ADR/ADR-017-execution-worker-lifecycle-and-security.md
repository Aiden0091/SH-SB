# ADR-017 — Execution Worker Lifecycle and Security Boundary

- **Status:** Proposed
- **Date:** 2027-01-01
- **Scope:** Python execution, worker process, GUI responsiveness, cancellation and trust

## Context

Generated Python is arbitrary program code. Running it on the GUI thread can freeze or terminate SH-SB. Running it in a separate process improves responsiveness, but does not automatically sandbox filesystem, network or operating-system access.

The runtime needs an explicit process lifecycle, protocol, result model and honest security boundary.

## Decision proposed

### Process boundary

- Use a separate worker OS process for each run.
- Use the interpreter selected by Run Configuration.
- Worker bootstrap is shipped with SH-SB and does not require SH-SB installed into the target project environment.
- The desktop owns an asynchronous ExecutionSupervisor.
- No generated code is executed with exec inside the GUI process.

### Protocol

Use a versioned JSON Lines protocol over worker stdin/stdout:

- protocol frames include version, run ID, message type and correlation ID where applicable;
- worker events include started, stdout, stderr, input-request, diagnostic, completed and failed;
- supervisor commands include input-response, cancel and shutdown;
- user stdout/stderr are captured and forwarded as typed events, never confused with protocol frames;
- malformed, oversized or out-of-sequence messages produce a controlled protocol failure;
- output buffers and message size are bounded.

Input uses request IDs so the supervisor can respond while the GUI remains responsive. If interactive input is not implemented initially, input() fails clearly rather than deadlocking.

### Lifecycle

States:

**QUEUED → STARTING → RUNNING → CANCELLING → SUCCEEDED | FAILED | CANCELLED | TIMED_OUT**

- Stop requests cooperative cancellation first, then terminates the worker after a grace period.
- Timeout uses a monotonic clock.
- Child-process cleanup is platform-specific: POSIX process group/session and a Windows process-tree/Job Object strategy.
- Cleanup is required after normal exit, crash, Stop, timeout and application shutdown.
- Exit code, duration, traceback, stdout/stderr and final state are captured in RunResult.

### Resource controls

- Configurable execution timeout.
- Bounded protocol message size and output buffers.
- One active run per graph/document for MVP.
- No automatic elevation or privileged command execution.
- No implicit dependency installation during Run.
- Project environment and working directory are explicit.

### Security statement

A worker process is **process isolation, not a security sandbox**. It executes with permissions of the selected user account and may access files, network and credentials available to that account.

MVP must:
- require an explicit Run action;
- show a trust warning for untrusted projects;
- expose interpreter and working directory;
- redact secrets from logs and metadata;
- avoid claiming that process separation prevents malicious code affecting the user's account.

OS sandbox/container/restricted-account mode is deferred until a separate threat model, implementation and acceptance suite exist. The UI must not label ordinary worker execution as Sandbox.

## Consequences

- Long-running programs do not block Qt when supervisor integration is correct.
- Runtime failures are contained better than in-process execution, but malicious-code guarantees remain limited.
- Cross-platform process-tree cleanup requires Windows/Linux integration tests.
- Worker protocol becomes a versioned compatibility boundary.
- Interactive input needs explicit multiplexing; it must not compete with the protocol reader.

## Alternatives considered

1. **Run generated code on GUI thread:** rejected because it blocks and can crash the desktop.
2. **Use a Python thread:** rejected because arbitrary Python execution cannot be safely terminated and shares process state.
3. **Claim subprocess equals sandbox:** rejected because OS permissions remain available.
4. **Automatically install dependencies during Run:** rejected because it mutates the environment without explicit action.

## Acceptance checks

- GUI remains responsive during long-running worker execution.
- Stop/timeout/app close do not leave orphan worker or child processes on Windows/Linux.
- stdout and stderr remain distinct and bounded.
- malformed worker protocol terminates safely.
- interpreter/environment selection follows Run Configuration.
- trust warning and secret redaction work.
