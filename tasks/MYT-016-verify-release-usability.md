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

### Partial installed execution checkpoint · 2026-12-06

- Usability owner: `lifecycle` agent reassigned to `codex/myt-016-usability`,
  worktree `/home/falcon/.codex/worktrees/myt-016-usability/mytthy`, baseline c02b8d6.
  No production source, dependency or lockfile change. This task remains open.
- Exercised `/usr/bin/mytthy` from the dnf-installed provisional preview RPM in
  `/tmp/mytthy-cleanroot`, using its libraries/fonts and private devpts through the
  packaging wrapper. Installed SHA256 equals the MYT-014/rebuilt default candidate:
  `4e955d16cdd22766019916e0a9978efa6990bb0604da3d9ae3208a5d45dccc13`.
  Source-verified package metadata replacement is coordinated by MYT-018; this
  record proves the stated runtime bytes, not unverified package provenance.
- Environment: reference Fedora 45 KDE Wayland, private KWin 6.8.4 with no XWayland.
  Personal account/config/history remained unchanged. Reconstructed the configured
  standard Oh My Zsh `robbyrussell` theme and `git` plugin from a copied OMZ tree,
  disabling updates and isolating custom/cache/startup/history locations; did not
  source the personal rc. Minimal Zsh was checked separately. Tab requested menus,
  arrows selected candidates, Enter accepted, Escape dismissed/cancelled.

| Fresh installed check | Result |
| --- | --- |
| Command/path/options | `mytth` menu navigated to `mytthy`; space/Unicode file accepted as `cat ./space\\ file-é.txt `; `git --ver` accepted as `git --version `. Acceptance retained an editable draft without executing. |
| No matches | Visible "No completions found."; draft unchanged. Screenshot visually reviewed. |
| Empty/whitespace | App-owned menus only, no unsolicited terminal input or leaked native menu; Escape retained empty/whitespace draft. Subsequent probe typing/copy passed. |
| Timeout/recovery | External six-second completer displayed the five-second timeout/error while readiness was temporarily absent. Screenshot at about 5.35 seconds showed unchanged draft/error; after shell readiness returned, draft copy and subsequent git completion passed. Late result did not replace the retry. This is native observation, not a new numeric performance gate. |
| Cancellation/retry | Builtin zselect slow completer allowed Escape cancellation while shell stayed foreground. Feedback cleared immediately in screenshot; after late completion, unchanged draft and subsequent git completion passed. |
| Foreground PTY | Shell read received `typed-pasted` from real keyboard plus Wayland clipboard paste; Ctrl+C interrupted `sleep 30`, and a subsequent command wrote the expected result. |
| Unicode/multiline and minimal shell | Unicode multiline draft round-tripped through native clipboard; caret edit retained the intended text. Separate minimal-Zsh git option completion passed. |
| Default geometry | Visually reviewed menu/no-match/pending/timeout/cancel screenshots keep default editor borders at y508..607. This does not substitute for the remaining narrow/enlarged/focus matrix. |

- Durable evidence: [partial run guide](attachments/MYT-016-native-2026-12-06/README.md),
  per-run results/logs and screenshots beneath it. The guide explains two stopped
  harness assertions (empty clipboard and foreground readiness) and the successful
  focused reruns. No app defect was established; do not turn those assertions into
  bug reports or claim the entire task passed.
- Reusable runner: `tools/verification/usability_checks.py`. Invocation for the
  next checkpoint (after preserving the installed root):
  `python3 tools/verification/usability_checks.py /usr/bin/mytthy <evidence-dir> --helpers /tmp/mytthy-verification-helpers --wrapper /home/falcon/RustroverProjects/mytthy/packaging/rpm/run-installed.sh --installroot /tmp/mytthy-cleanroot --omz-source /home/falcon/.oh-my-zsh`.
  `--recovery-only` skips previously checked command/path/options; `--after-empty`
  also skips empty/whitespace cases. The runner now makes its own isolated OMZ copy.
  Python syntax and diff checks passed; existing integrated Rust tests/Clippy were
  already passing on these same runtime sources and were not redundantly rerun.
- Remaining acceptance: fresh installed settings reset/persistence/relaunch and
  error/unknown-key cases; changed account shell and unsupported-shell routing;
  full output mouse drag/wrapped/scrollback selection/clipboard and FR-5 matrix
  (including selected foreground and unknown state); plain/wrapped/Unicode pointer
  caret/drag/history and suffix/non-end-caret completion; narrow/enlarged/multiline
  stable geometry with focus/selection/pointer targets and submission/readiness
  transitions. Reuse MYT-014 fresh lifecycle/font/tabs evidence explicitly, and
  existing unit regressions where appropriate, without calling historical native
  evidence fresh installed coverage.
- Native/root reservation released; all test contexts ended. Coordinator can
  replace package metadata and clean the completed packaging worktree. No
  performance batch should start until remaining MYT-016 acceptance is settled.
  User revised wrap-up policy to five-hour 95% used (5% remaining); preserve a
  durable checkpoint before another substantial batch as that point approaches.

### Bounded geometry checkpoint · 2026-12-06

- After MYT-018 reinstalled the final source-verified RPM (same runtime checksum),
  ran one bounded installed geometry scenario at 320x600 frame size, 24-point
  font, and a multiline draft. Saved script `tools/verification/geometry_checks.py`
  and [geometry evidence](attachments/MYT-016-native-2026-12-06/geometry/results.json).
- Editor interior pixels stayed y381..538 (borders y380..539) through selection,
  completion request/no-match feedback, pending external completion, readiness
  loss and wrapped five-second timeout/error. Selection text `space` copied
  unchanged before/after request/dismissal; typing replaced that selection at the
  intended caret. The slow-request draft remained unchanged and editable after
  readiness returned. Error text stayed readable inside the fixed footer.
- Visual review showed this narrow selected-caret request returned no matches,
  not a suggestion menu. Therefore this checkpoint establishes narrow/enlarged
  no-match/pending/error geometry and keyboard selection/caret behavior, not
  narrow suggestion-menu geometry. The screenshot/event labels were corrected
  accordingly; do not infer menu coverage from a request alone.
- Harness preparation corrected ASCII multiline input to paste rather than
  submitting Enter, and used actual captured fill color (43,45,49) for pixel
  bounds. These were test setup issues, not application defects. Prior Unicode
  multiline tests already used paste and remain valid.
- Still pending: narrow/enlarged suggestion-menu and pointer/drag geometry,
  short-lived submission transition coverage on the installed artifact, plus the
  broader FR/settings/shell/selection/history matrix listed in the previous
  checkpoint. MYT-016 remains open. No new native cases or retries start after
  the user's five-hour 95%-used wrap-up point. All native/root contexts ended;
  work is durable and this clean job worktree can be retained for remaining checks.
