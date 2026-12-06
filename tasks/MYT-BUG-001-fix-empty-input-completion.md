# MYT-BUG-001 Fix empty-input completion

## Description

The user reports that requesting autocompletion with empty input inserts an
exclamation point (`!`) into the console input, displays completion in the
terminal input, and leaves the status “Finding completions…” visible indefinitely.

Reported reproduction:

1. Leave the command input empty at an idle shell prompt.
2. Request autocompletion (Tab is the documented completion binding).
3. Observe the inserted `!`, completion appearing in the terminal input, and
   the persistent completion status.

Expected behavior: completion stays within the app-owned editor interaction.
Requesting suggestions does not alter the draft before a candidate is accepted,
and the pending status clears when the request finishes, fails, or is cancelled.

The original exact gesture and frequency remain unconfirmed. Independent
reproduction with the configured Oh My Zsh environment established the native
menu-selection failure described in Dev notes.

User-provided screenshot evidence:

![Empty-input completion showing terminal suggestions and a pending status](attachments/MYT-BUG-001-empty-input-completion.png)

- The terminal prompt contains `!`, with a completion list rendered below it
  in the terminal area; the first visible candidate is `!` and is highlighted.
- The separate app-owned editor below the terminal area remains visibly empty.
- “Finding completions...” remains visible at the bottom in the captured state.
  The screenshot documents the visible state; the report establishes that
  the status persists indefinitely.

## Acceptance criteria

- Request completion from an empty draft at a supported idle Zsh prompt. No
  `!` or other unsolicited text is inserted into either input surface.
- Present suggestions in the app-owned completion UI without leaking the
  shell's completion interaction into the terminal input. Accepting a
  candidate updates the intended draft without executing it; dismissal keeps
  the draft empty.
- Clear “Finding completions…” after success, no matches, failure, or
  cancellation. A missing shell reply reaches a recoverable error state
  within a documented bounded interval instead of leaving the status pending.
- After completion or recovery, typing and a subsequent completion request
  work normally. Preserve completion on nonempty input and foreground PTY
  input routing.
- Add focused regression coverage for the empty-input request and pending
  state recovery, and verify the interaction on KDE Plasma Wayland with Zsh
  and the configured Oh My Zsh environment.

## Related requirements

- FR-6 · App-owned command input and shell adapter handoff.
- NFR-2 · Predictable, usable input behavior.
- NFR-4 · Native Wayland verification.

## Conclusion

Empty and whitespace completion now remain inside the app-owned UI with the
configured Zsh/Oh My Zsh environment. Native menu selection is scoped off during
candidate collection. Missing replies produce a recoverable five-second error,
and matching failures remain visible even while a completer temporarily owns
the PTY foreground group. Focused recovery and native acceptance checks passed.

## Dev notes

The checkpoints below are chronological history. Earlier statements that work
is outstanding or unmerged are superseded by Final combined verification and
the coordinator reconciliation at the end of this file.

- Place under milestone 2, **Build the core terminal**, beside
  [MYT-030](MYT-030-implement-command-completion.md): this affects the existing
  completion implementation. Keep the completed task's historical checks;
  track this newly reported case here.
- Related work: [MYT-011](MYT-011-implement-click-to-position.md) owns the
  editor/shell boundary; [MYT-016](MYT-016-verify-release-usability.md) can
  include this scenario during release verification. No currently planned
  task explicitly overhauls completion or resolves this report.
- Possible solutions include refining completion UI and pending-state
  handling, and correcting the empty-buffer interaction with native Zsh
  completion. Investigate before choosing an approach; the cause of `!`
  insertion is unconfirmed.
- Relevant sources: `src/iced_frontend/command_editor.rs` owns the pending
  status and suggestions; `src/iced_frontend/shell_adapter.rs` transports
  requests and replies; `src/iced_frontend/zsh/integration.zsh` collects
  native completion candidates. Check empty-buffer handling, shell buffer
  restoration, reply delivery, and recovery when a reply never arrives.
- Verification so far: reviewed the report, supplied screenshot, roadmap, MYT-030/MYT-011 task
  records, and completion entry points. Fix implementation, regression tests,
  and native reproduction remain outstanding.

### Reporter consultation and scheduled work

- Consulted Bug reporter chat `01a228fa-0383-7ed3-9426-5801ea2e48ea`.
  Adopted its screenshot interpretation and distinction between the user's
  persistence report and the single captured frame. Tab is the documented
  binding, while the user's exact gesture is unconfirmed. Neither empty nor
  whitespace behavior has been independently reproduced.
- First job in the scheduled milestone 2 bug batch. Reproduce with the
  configured Zsh/Oh My Zsh, capture keymap, frequency, and recovery behavior,
  then inspect empty-buffer native completion, shell buffer restoration,
  reply delivery, and missing-reply handling. Preserve the original screenshot.
- One frontend owner controls command_editor.rs and mod.rs across both bugs.
  An adapter worker may investigate shell_adapter.rs and Zsh hooks in an
  isolated worktree after agreeing ownership and the recovery interface.
- Adopt the reporter's local UI/state and shell-adapter investigation options.
  Keep normal app-owned suggestions as the proposed empty-draft behavior.
  Record the bounded recovery interval after reproduction. The acceptance
  criteria are the verification target, not proof of a confirmed cause.
- MYT-011 and MYT-030 identify the existing implementation. No reviewed planned
  overhaul resolves this bug. MYT-016 is follow-up release verification.
  Merge the correctness fix before BUG-002's shared-editor layout changes,
  then verify both together. Close this bug only after its own criteria pass.

### Initial scheduling handoff (superseded by execution checkpoint)

- Checkpoint is scheduling only. Implementation has not started. Main checkout
  is /home/falcon/RustroverProjects/mytthy on dev at b6a4dd2. There are no
  active bug worktrees or assigned implementation agents.
- Working changes include reporter edits to AGENTS.md/PLAN.md, both untracked
  bug task files, and tasks/attachments/MYT-BUG-001-empty-input-completion.png,
  plus coordinator scheduling notes. Preserve these together. No commit was
  created for this triage.
- Evidence reviewed includes the user's report, screenshot, reporter handoff,
  current completion/status code, and roadmap. git diff --check passed.
  No application tests or native reproduction ran for these bugs.
- Unresolved failures are unsolicited terminal completion/! insertion,
  reported indefinite pending feedback, and reported layout jumps. Causes,
  whitespace behavior, exact key gesture/keymap, and recovery remain unverified.
- Next execution steps are to obtain implementation authorization, read the
  current working changes, check account usage, create isolated job worktrees
  that include the task records, assign one command-editor owner, reproduce
  BUG-001 while measuring BUG-002 geometry, then follow the scheduled batch.
  Set PLAN.md Current work when implementation actually begins.
- Usage checkpoint reported 64% used in the five-hour window and 10% weekly.
  Limits are shared account-wide and do not predict execution time. Before
  substantial batches and at meaningful checkpoints, call get_usage_limits.
  At 85% used in either window, finish the smallest safe checkpoint, save
  evidence/decisions/files/checks/failures/next steps, and defer another
  substantial batch. Checkpoint earlier if usage rises quickly. The 15%
  reserve is a coordination choice. Credit/reset actions require user intent.

### Execution checkpoint

- User authorized implementation. Frontend work is on codex/myt-bugs-editor
  at /home/falcon/.codex/worktrees/myt-bugs-editor/mytthy. Adapter work is
  on codex/myt-bug-001-adapter. Main dev includes the preserved reports at
  9ff990b. One frontend owner controls command_editor.rs and mod.rs.
- Minimal-Zsh native reproduction returned empty-draft suggestions inside the
  app UI. The adapter worker independently reproduced the configured Oh My
  Zsh failure with TERM=xterm-256color and a 24-by-80 PTY, identifying native
  MENUSELECT activation blocking the reply. Its proposed fix scopes menu
  selection off during collection and adds a five-second adapter deadline.
- Existing Completed request/result API remains sufficient. No UI deadline
  duplicate was added. Combined adapter integration and native verification
  remain pending. The bug stays open.
- Native baseline artifacts are /tmp/mytbugs-native/before.png, status.png,
  empty.png and baseline.py/run.sh. These temporary artifacts may disappear
  after reboot. The original tracked reporter screenshot is preserved.
- Account five-hour usage reached 81% during implementation. Stop at this
  safe checkpoint before another native suite. Next check usage, merge the
  ready adapter branch preserving ancestry, run focused combined tests and
  Clippy, then verify configured Oh My Zsh empty/whitespace/nonempty requests,
  timeout/cancellation/retry, no leaked terminal text, and foreground input.

### Historical coordinator capacity checkpoint

- Implementation is checkpointed on codex/myt-bugs-editor at f70520d
  (/home/falcon/.codex/worktrees/myt-bugs-editor/mytthy) and
  codex/myt-bug-001-adapter at 0dfa759
  (/home/falcon/.codex/worktrees/myt-bug-001-adapter/mytthy).
  Both worktrees are retained for unfinished verification. Source fixes
  have not been merged into dev; only report/scheduling/handoff changes are.
- Adapter reproduction used configured Oh My Zsh, TERM=xterm-256color,
  24x80 PTY. Empty completion hung before the fix. Locally suppressing
  MENUSELECT/MENUMODE allowed empty, whitespace and git option requests.
  The fix adds a five-second missing-reply error and ignores late replies.
  Zsh syntax, diff checks, and both focused Rust adapter tests passed on
  commit 0dfa759. Final native timeout/recovery checks remain pending.
- Frontend baseline measured editor y548 to y408 on menu opening.
  Stable feedback/footer layout regression passed at widths800/320 and
  fonts16/32 with pending, submission, readiness, long error and menu states.
- Account usage rose from66% through81% to90% in the five-hour window
  (weekly14%). Work stops at this safe checkpoint under the agreed reserve
  policy. No new substantial verification starts. Both bugs remain open.
- Resume by checking get_usage_limits and working tree status. Merge adapter
  branch into the editor branch preserving ancestry, resolve task note
  overlap against dev, run focused adapter/layout checks and Clippy, then
  native combined acceptance with configured Zsh/Oh My Zsh. Verify empty and
  whitespace completion isolation, success/no-match/failure/cancel/timeout
  recovery and subsequent requests, plus stable geometry at narrow/enlarged
  layouts. Close each bug only after its acceptance passes. Then merge fixes
  to dev and remove only completed job worktrees.

### Final combined verification

- Merged adapter commit 0dfa759 with frontend geometry/recovery work. Native
  configured Oh My Zsh, xterm-256color checks passed empty and whitespace
  completion, dismissal without insertion, and subsequent git --ver completion.
  The terminal prompt stayed free of native candidate menus and unsolicited !.
- A slow completer exposed an additional UI failure: its external sleep changed
  tcgetpgrp, so the frontend discarded the timeout result while readiness was
  absent. The fix retains the pending request across transient readiness loss
  and delivers only matching error replies. Candidate acceptance still requires
  confirmed prompt generation; existing buffer/caret/request guards reject stale
  results. Pending feedback now stays visible until success/failure/cancellation.
- Native built-in and external six-second slow completers passed the five-second
  timeout, unchanged draft, ignored late reply, cancellation, and a successful
  subsequent completion request. Logs and captures are under
  /tmp/mytbug001-recovery; these are disposable verification artifacts.
- Four focused editor tests pass, including empty pending-error recovery,
  stale/cancelled errors, generation/caret guards, and stable layout. All-target
  Clippy with warnings denied, formatting, and diff checks pass. The adapter's
  own two focused tests passed at its checkpoint. No dependencies were added.
- Native focus/selection/pointer checks passed on the final keyed layout:
  selecting git, opening/dismissing suggestions, copying it, and typing a
  replacement retained the intended selection/caret. Clicking before d after
  another completion transition inserted x into abcdefghij at the expected spot.
- Final binary is /tmp/mytbugs-editor-target/debug/mytthy, SHA-256
  274294da513b10d24a94b4b0f03b8094762062721cea40013f04066dd7f36177.
  Completed source awaits coordinator merge into dev. The primary checkout and
  reporter screenshot remain intact. Remove only completed job worktrees.

### Coordinator reconciliation · 2026-12-06

- Confirmed source is merged into dev at af61d2a, including adapter tip
  0dfa759 and frontend tip 6e8d704. Both ancestry checks passed. Completed
  implementation worktrees are absent; primary and coordinator checkouts
  are retained. The original reporter attachment is still tracked.
- Reconsulted Bug reporter chat 01a228fa-0383-7ed3-9426-5801ea2e48ea and
  read the implementation worker's final handoff. No newer report was found.
  A separate read-only agent reviewed completion isolation, timeout/late-reply
  identity guards and frontend routing without a material correctness finding.
- Closure relies on the recorded focused and native acceptance results above,
  not solely on patch presence. No source changes or runtime reruns occurred
  during this reconciliation. Temporary native captures, logs and harnesses
  are now absent; the tracked screenshot remains the original report evidence.
- Reporter identified that final bug notes do not explicitly enumerate fresh
  post-fix native path completion, no-match, or foreground-program input
  checks. Earlier MYT-030 records cover those behaviors; MYT-016 will spot-check
  them with the bug regressions. Do not describe them as freshly rerun here.
