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

## Conclusion

The integrated release candidate passed the fresh native KDE Wayland lifecycle
matrix on the reference environment. Failure diagnostics, independent sessions,
resize under output, pending work and resistant-shell shutdown behaved as expected.
No production source change was needed. Durable verification tooling and evidence
now support the remaining release batches; installed-package replay remains MYT-018.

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

### Execution results · 2026-12-06

- Lifecycle owner: `lifecycle` agent, branch `codex/myt-014-lifecycle`, worktree
  `/home/falcon/.codex/worktrees/myt-014-lifecycle/mytthy`; source baseline 03743c0.
  The coordinator's later license/metadata change does not alter runtime source.
- Built the unmodified default release with
  `CARGO_TARGET_DIR=/tmp/mytthy-part3-target cargo build --locked --release`.
  Binary SHA256: `4e955d16cdd22766019916e0a9978efa6990bb0604da3d9ae3208a5d45dccc13`.
- Current reference software is Fedora 45 KDE Plasma Wayland, x86_64, KWin 6.8.4;
  earlier Fedora 44/KWin 6.8.3 records are historical. The private virtual KWin
  instance had no XWayland and no inherited host display/bus connection. Client
  protocol excerpts establish Wayland registry/bindings. No personal account,
  startup files, history or saved settings were changed.

| Check | Fresh result |
| --- | --- |
| Missing, non-executable and non-UTF-8 account-shell paths | Actionable path/OS or encoding diagnostic, responsive error window and close. A failed new tab left the existing shell and input usable. |
| PTY and worker startup faults | Process-local PTY-unlock ioctl EIO and supervisor pthread_create EAGAIN both showed actionable errors; windows closed without hanging. |
| Shell/window/tab lifecycle | Normal shell exit, close during delayed account lookup (no shell started), active/background tab close, four-tab window close and three new-process cycles passed; tracked shells were cleaned. |
| Running and resistant jobs | Closing with a foreground sleep cleaned shell/job. A shell ignoring SIGHUP exited through the existing grace-period/pidfd fallback. |
| Pending submission/completion | Disposable delayed accept and slow completer produced visible Submitting/Finding completions states. Close cleaned shell and external fixture children. Pending background-tab close preserved the surviving tab's draft and subsequent submission. |
| Output and resize | 240 lines/s output continued through PTY dimensions 22x81, 19x65, 15x31 and 28x92. A new tab remained usable. |
| Settings/font under output | Native pointer interaction opened settings, saved 24 points and visibly enlarged output; PTY changed 22x81 to 11x40. Writer and shell were cleaned on window close. |

- Commands and durable tooling:
  `python3 tools/verification/build_helpers.py /tmp/mytthy-verification-helpers`;
  `python3 tools/verification/lifecycle_checks.py /tmp/mytthy-part3-target/release/mytthy tasks/attachments/MYT-014-native-2026-12-06 --helpers /tmp/mytthy-verification-helpers`.
  An additional targeted `--handoff-only` run saved surviving-tab evidence in the
  `handoff/` subdirectory; the runner includes that case in future complete runs.
- Existing focused checks passed: `cargo test --locked --bin mytthy` (12 tests),
  and `cargo test --locked --no-default-features --lib session::tests` (2 tests),
  both with the shared CARGO_TARGET_DIR above. Helper compilation, Python syntax
  checks and `git diff --check` passed. No new dependency or lockfile change.
- Evidence: [results](attachments/MYT-014-native-2026-12-06/results.json),
  [pending submission](attachments/MYT-014-native-2026-12-06/pending-submission-before-close.png),
  [pending completion](attachments/MYT-014-native-2026-12-06/pending-completion-before-close.png),
  [saved settings](attachments/MYT-014-native-2026-12-06/font-settings-saved.png),
  [enlarged output](attachments/MYT-014-native-2026-12-06/font-output-after.png),
  and concise per-case diagnostic/Wayland logs alongside them. Screenshots of
  pending states, launch errors, settings and enlarged output were visually reviewed.
- Harness development initially exposed private-compositor renderer and synthetic
  click timing problems; these were corrected in the test environment, not treated
  as app failures. The added tab-handoff check also waits for a disposable ZLE
  readiness marker before typing, rather than treating a shell PID as readiness.
  Settings success is established by the saved configuration and
  changed PTY dimensions in the advanced case, not by an unverified click request.
- Failure coverage uses representative PTY allocation and supervisor startup paths;
  arbitrary allocator failures, worker panics and pidfd-unavailability were not
  separately injected. No such failure was observed. Native virtual-compositor
  checks do not measure physical display latency; performance remains MYT-015.
- Handoff: coordinator may integrate this branch and close MYT-014's milestone
  entry. MYT-016 owns configured Oh My Zsh/full usability checks, MYT-015 performance,
  and MYT-018 installed RPM replay. The controller supports arbitrary binary paths
  and `fixture=False, wayland_debug=False` for unmodified artifact observations.
  Keep test-only interposer/logging out of reported release performance numbers.

- Coordinator integration checkpoint: merged 99b4d03 into dev at 70b65a4;
  recorded closure at c02b8d6. Formatting, seven shared-library tests, all-target
  Clippy with warnings denied, GUI-free library check and locked release rebuild
  passed. The rebuild retained the same binary SHA256 above; the agent's 12
  frontend tests remain applicable. Completed lifecycle worktree was removed
  after ancestry verification and owner relocation to MYT-016.
