# MYT-016 Verify release usability

## Description

Verify the integrated release candidate with fresh configuration on native KDE
Plasma Wayland. Cover every shipped feature, including the completion recovery
and stable editor geometry fixes. Preserve personal configuration and history.

## Acceptance criteria

- Record revision, build/features, compositor/session evidence, actual shell and
  completion configuration/bindings, steps, expected/observed results and durable
  evidence references. Distinguish recorded Part 2 results from fresh release checks.
- Verify fresh configuration, discoverable settings, font apply/reset across
  existing/new tabs and relaunch, invalid input and load/save errors. Preserve
  unknown settings keys and existing settings files when testing migration/save.
- Verify account-default shell selection, a changed shell in a new tab, configured
  Zsh with Oh My Zsh, minimal Zsh and an unsupported shell using normal PTY input.
- Verify independent tabs/drafts, switching/closing, output drag selection across
  wraps and scrollback, clipboard copy/paste including multiline input, and FR-5:
  idle selection copies; idle with no selection clears draft and forwards Ctrl+C;
  foreground execution interrupts even with selection; unknown state forwards.
- Verify plain/wrapped/multiline and Unicode editor click placement, drag selection,
  focus, history, submission acknowledgement and editing after submission. Confirm
  frontend behavior survives tab switches, resizing and settings changes.
- Verify command, path (including spaces/Unicode) and option completion; candidate
  navigation/acceptance/dismissal; suffix/caret preservation; and no-match feedback.
  Acceptance edits without executing; dismissal leaves the draft unchanged.
- Freshly verify empty and whitespace-only completion with configured Oh My Zsh:
  app-owned suggestions, no unsolicited `!` or terminal menu, success/no-match/error
  clearing, cancellation, five-second missing-reply recovery, ignored late replies,
  and typing plus a subsequent successful request after cancellation/timeout.
- Freshly verify foreground-program input and paste/interrupt routing while a
  supported shell runs an interactive program. Completion must not take over that
  input. Include readiness loss and stale results across prompt/tab/session changes.
- Freshly verify stable editor bounds through idle, suggestions, pending completion,
  submission, readiness loss and wrapped/long error feedback. Cover multiline
  drafts, narrow width and enlarged fonts; preserve focus, caret, drag selection,
  pointer targets and draft. Use existing layout regression for short-lived states
  plus native observation; record any state not captured natively rather than
  claiming every transition was observed.
- Run all shipped features on native Wayland and record failures as release blockers
  until resolved and rechecked. MYT-018 repeats the matrix against the installed RPM.

## Related requirements

- FR-1, FR-2, FR-3, FR-5, FR-6 · Core terminal acceptance.
- NFR-2 · Usable settings and predictable input behavior.
- NFR-4 · Native KDE Plasma Wayland verification for every shipped feature.

## Dev notes

### Execution ownership and dependencies

- Batch 2 in [MYT-018](MYT-018-package-and-verify-first-release.md#proposed-batches).
  Usability agent owns this task and test fixtures. It takes exclusive ownership
  of `command_editor.rs`, `grid.rs`, `settings_view.rs` for agreed fixes. Coordinator
  retains `mod.rs` and shared files; adapter/Zsh changes require explicit ownership
  transfer and interface agreement. No competing native test session.
- Final checks depend on integrated MYT-014. Package preparation may run alongside
  this work without modifying frontend files or disturbing the test desktop.
- Reuse existing command-editor geometry/identity tests, shell-adapter deadline
  tests, grid selection/paste tests, and settings persistence/validation tests.
  Add tests for confirmed gaps/defects, not merely for the planning checklist.
- Preserve `$XDG_CONFIG_HOME/mytthy/settings.toml`, the integer
  `terminal_font_size_points` field, unknown TOML keys, atomic saving, account-shell
  lookup, normal Zsh startup and history semantics, and private adapter channels.
  Use disposable XDG/ZDOTDIR/HISTFILE locations and process-local account fixtures;
  test the configured Oh My Zsh behavior without writing personal history/settings.
- New defects use the independent MYT-BUG numbering and link under the affected
  milestone. Closed BUG-001/002 stay closed on their recorded evidence unless a
  new failing check warrants reopening. MYT-011/030 are references, not overhaul
  dependencies or substitutes for regression acceptance.

### Evidence and adopted consultation · 2026-12-06

- Read and consulted Bug reporter chat `01a228fa-0383-7ed3-9426-5801ea2e48ea`
  on local. It reports no newer bugs. Adopted its distinction between the original
  screenshot (one visible state) and the user's persistence report, and its matrix
  of release gaps. The original gesture/keymap/frequency remain unknown; record
  the actual bindings/configuration used for new tests rather than inventing them.
- BUG-001 records configured Oh My Zsh MENUSELECT reproduction and passing native
  empty/whitespace, timeout/cancel/retry and late-reply checks. BUG-002 records stable
  narrow/enlarged multiline geometry, focus/selection/pointer checks. Submission
  geometry was covered by renderer regression because native status was brief.
- Adopted reporter advice to freshly enumerate path completion, no-match feedback
  and foreground PTY input: final bug notes do not individually enumerate these
  cases. Earlier MYT-030 checks are historical coverage, not fresh post-fix proof.
- Read and consulted Plan roadmap part 2 batches chat
  `01a1ea0b-c003-7c10-bcce-257cce601be3` on local. Adopted its recommendation
  for distinct minimal-Zsh and configured-Oh-My-Zsh runs and a shared candidate
  with MYT-014. Current source confirms keyed editor/fixed scrollable feedback and
  matching timeout guards; source presence alone does not establish UI acceptance.
- Current dev e845c6e reconciles older notes saying bugs were open. Its ancestry
  contains 0dfa759 and 6e8d704. Conclusions/final verification supersede chronological
  checkpoints. Temporary native captures/harnesses are unavailable; retain the
  tracked reporter screenshot as original failure evidence only.
- No application tests, fresh native checks or new bug reproduction ran during
  planning or these consultations. All release acceptance checks remain pending.
