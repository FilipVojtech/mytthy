# MYT-014 Verify terminal lifecycle

## Description

Verify terminal startup, failure reporting, resize, sustained output, and shutdown
on the integrated Iced/tiny-skia/Alacritty release candidate. Fix confirmed
lifecycle defects without moving blocking shell or PTY work onto the UI thread.

## Acceptance criteria

- Record the candidate revision, build command, environment, commands, results,
  and evidence paths for automated and native KDE Plasma Wayland checks.
- Verify invalid/missing/non-executable shell paths and PTY/worker startup
  failures show actionable context without freezing the UI or damaging other tabs.
  Use controlled fault injection where necessary; record unexercised paths.
- Verify normal shell exit, close during startup, repeated open/close, active and
  background tab close, last-tab close, and window close with multiple sessions.
- Close a session during a foreground command, sustained output, and pending
  completion/submission. Check shell/worker cleanup, no stale replies to other
  tabs, no orphaned fixture processes, and no UI hang. Exercise a shell ignoring
  SIGHUP and verify the existing delayed termination/reaping path.
- Resize repeatedly during output, including narrow windows and font changes;
  verify PTY dimensions, terminal reflow and continued input/output. Other tabs,
  settings and window controls remain usable under sustained output.
- Run applicable existing checks and add focused regression coverage only for
  uncovered failure behavior or confirmed defects. Record all remaining failures;
  close this task only when its acceptance checks pass.

## Related requirements

- FR-1 · Configured shell startup.
- FR-5, FR-6 · Interrupt and input behavior across lifecycle transitions.
- NFR-1, NFR-2, NFR-4 · Responsive, usable native Wayland terminal.

## Dev notes

### Execution ownership and dependencies

- Batch 1 of the [Part 3 execution plan](MYT-018-package-and-verify-first-release.md#proposed-batches).
  Lifecycle agent owns this task, `src/iced_frontend/session.rs` and any required
  shutdown changes. Coordinator alone edits `mod.rs`, shared policy, Cargo files,
  PLAN.md and AGENTS.md unless explicitly transferring ownership before work.
- Start from the agreed integrated dev revision. MYT-008/012/029 and both closed
  completion bugs are prerequisites already integrated, not tasks to repeat.
  Lifecycle fixes gate final usability, performance and installed-package checks.
- Preserve stable session identity, background PTY work, close/publication race
  handling, and prompt/request generation guards. Preserve settings and shell
  integration formats; coordinate with MYT-016 before changing input routing.

### Verification method

- Inspect current tests first. Start with shared session policy and affected
  frontend tests; use a small PTY fixture for failures, dimensions, PID/process
  group tracking and shutdown. Observe cleanup after the existing one-second
  shell hangup grace; this is implementation behavior, not a new performance target.
- Use disposable shell startup/history and XDG directories. Account-shell fault
  injection must be process-local or confined to a disposable account/namespace;
  do not change the user's login shell. Track fixture children explicitly and
  clean them up even when a check fails. Confirm intended foreground job cleanup;
  do not promise termination of intentionally detached processes.
- Confirm native Wayland using compositor/client evidence with no XWayland
  fallback. Run real keyboard/pointer interactions on KDE Plasma Wayland; PTY
  harnesses alone do not prove UI responsiveness or window lifecycle behavior.

### Planning checkpoint · 2026-12-06

- Primary checkout was clean dev at e845c6e, matching local origin/dev; af61d2a,
  adapter 0dfa759 and frontend 6e8d704 are ancestors. No remote fetch was done.
- Read and consulted Plan roadmap part 2 batches chat
  `01a1ea0b-c003-7c10-bcce-257cce601be3` on local. Adopted its integrated-session
  architecture and prior MYT-029/012 lifecycle evidence as background. Its warning
  that older window checks predate tabs/editor/completion makes fresh combined
  shutdown verification a Batch 1 gate. Source confirms background supervision,
  Drop/close handling and the resistant-shell fallback; presence is not a pass.
- Prior native results are recorded in MYT-008/012/029. Temporary captures and
  harnesses are unavailable. This planning pass performed source/history review,
  not application tests or native runtime verification. Implementation has not
  started; all acceptance checks remain pending.
