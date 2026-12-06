# MYT-BUG-002 Prevent status-message layout jumps

## Description

The user reports that showing or hiding a status message shifts the command
input, making the UI jump during status transitions.

Reported reproduction:

1. Open the terminal with the app-owned command editor visible.
2. Trigger an interaction that shows a status message, such as requesting
   completion.
3. Observe the input move as the message appears or disappears.

Expected behavior: status visibility and text updates preserve the input's
position and usable editing area at a fixed window size. Status feedback
remains readable without disrupting typing or pointer targeting.

The report follows [MYT-BUG-001](MYT-BUG-001-fix-empty-input-completion.md),
whose screenshot shows the completion status below the editor. That still
image establishes the layout, but does not demonstrate motion. The exact
affected status messages and transition sequence remain to be verified;
independent reproduction and measured fixed geometry are recorded below.

## Acceptance criteria

- At a fixed window size and font size, showing, updating, and hiding
  completion status leaves the command editor's position and dimensions
  unchanged.
- Verify the same layout stability for submission, prompt-readiness, and
  error feedback, including longer messages at a narrow window width.
- Status transitions preserve the draft, caret, selection, focus, and
  pointer hit targets. Feedback remains readable without covering editable
  text or hiding necessary error details.
- Verify repeated status transitions on KDE Plasma Wayland with both
  single-line and multiline drafts, using the default and an enlarged font.
  Record before/after geometry or a recording that demonstrates stability.

## Related requirements

- FR-6 · App-owned command input.
- NFR-2 · Predictable, usable input behavior.
- NFR-4 · Native Wayland verification.

## Conclusion

The editor now keeps a stable position and size as suggestions and status
feedback change. Suggestions precede a keyed editor widget, and a fixed,
scrollable feedback region handles readiness and wrapped errors without
recreating the input state. Focused layout and native Wayland checks passed.

## Dev notes

The checkpoints below are chronological history. Earlier statements that work
is outstanding or unmerged are superseded by Final combined verification and
the coordinator reconciliation at the end of this file.

- Place under milestone 2, **Build the core terminal**: this refines the
  existing editor layout from [MYT-011](MYT-011-implement-click-to-position.md)
  and completion UI from [MYT-030](MYT-030-implement-command-completion.md).
- `src/iced_frontend/command_editor.rs` conditionally appends completion,
  submission, readiness, and error text below the editor. Inspect the parent
  layout as well to establish how these height changes move the editor.
  This is a likely investigation path, not a confirmed root cause.
- Possible solutions include reserving stable space for feedback or placing
  feedback in a stable UI region. Choose a layout that handles wrapping and
  font changes without obscuring content.
- MYT-BUG-001 concerns completion correctness and a stuck pending state;
  this task concerns layout stability when status transitions occur normally.
  The fixes can be coordinated, but resolving the stuck status alone does
  not satisfy this task.
- Reviewed the roadmap for a planned overhaul. No existing future task
  explicitly replaces status layout. [MYT-016](MYT-016-verify-release-usability.md)
  can verify the result during release checks; it is not an implementation
  dependency.
- Verification so far: reviewed the report, roadmap, and conditional status
  layout. Implementation and native interaction checks remain outstanding.

### Reporter consultation and scheduled work

- Consulted Bug reporter chat `01a228fa-0383-7ed3-9426-5801ea2e48ea`.
  Adopted the user's movement report and the reporter's caution that the
  still screenshot proves layout, not motion. Submission, readiness, long
  errors, and enlarged fonts are verification cases, not confirmed failures.
- Capture editor bounds while reproducing BUG-001, then schedule the layout
  fix after its correctness changes to avoid concurrent edits to
  command_editor.rs/mod.rs. One frontend owner controls both files.
  There is no hard functional dependency on BUG-001.
- Evaluate reserved feedback space and a stable feedback region against
  narrow widths, wrapping, font changes, focus, and pointer targets. Choose
  after measuring geometry. Clearing a stuck status alone does not satisfy
  this bug's acceptance criteria. A broader UI refinement remains an option
  if the current layout cannot keep feedback readable and input stable.
- No reviewed roadmap task overhauls the status area. MYT-011/MYT-030 are
  completed implementation references; MYT-016 verifies the release result.
  Run combined native Wayland checks after both fixes and close this bug
  only when its own acceptance criteria pass.

### Initial scheduling handoff (superseded by execution checkpoint)

- Scheduling is complete; implementation and geometry reproduction are pending.
  The shared batch/workspace/usage handoff is recorded in MYT-BUG-001.
  PLAN.md Current work correctly records no active roadmap task.
- Next, measure the editor bounds across completion status transitions during
  BUG-001 reproduction. After its correctness changes, the same frontend
  owner chooses and implements stable feedback geometry, then checks wrapping,
  enlarged fonts, focus, selection, and pointer targets on native Wayland.
- Both bugs remain open. Preserve reporter edits and the original attachment;
  no tests beyond documentation diff checks have run for this bug batch.

### Execution checkpoint

- Native minimal-Zsh baseline reproduced editor motion when suggestions
  appeared: editor top moved from y=548 to y=408 at the fixed 800-by-500
  window. A no-match probe did not establish the reported status-only
  transition, so that path still needs explicit native verification.
- Scoped fix puts suggestions before the editor and reserves a feedback slot
  below it at ceil(font_pixels * 2.5). Long feedback scrolls inside that slot.
  The editor's own height and caret/selection state are preserved. No broader
  editor replacement or dependencies were introduced.
- The focused Iced layout regression passed at 800/320-pixel widths and
  16/32-pixel fonts. Pending completion, submission, unknown readiness, a long
  wrapped error, and a candidate list retained identical editor bounds and
  draft/caret. cargo fmt passed. The baseline frontend tests passed before
  the new regression was added. Final combined Clippy remains pending.
- Fix and regression are saved in command_editor.rs on codex/myt-bugs-editor.
  Native after-fix geometry, repeated single/multiline transitions, keyboard
  focus, selection, and pointer targeting are still pending. Keep this bug
  open until those acceptance checks pass. Resume with the shared BUG-001
  checkpoint and the account-usage check.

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

- Reproduced the baseline menu transition moving the editor top from y548 to
  y408 at an 800-by-500 window. After the fix, idle/menu bounds were y508..607.
  Native screenshots confirm the suggestions occupy space above the editor,
  while feedback occupies its fixed slot below.
- A private KWin run resized the window to 340-by-620 and applied 24-point
  terminal/editor font. The enlarged multiline editor had identical measured
  borders y460..619 through idle, completion result/menu, dismissal, pending,
  lost readiness, wrapped timeout error, and subsequent editable text. Its full
  draft copied unchanged after transitions. Captures are under
  /tmp/mytbugs-native/narrow-*.png and geometry.log.
- The narrow error capture visibly displays readiness plus the wrapped timeout
  reason and recovery instruction without covering editable text. Longer errors
  scroll inside the fixed footer. Actual keyboard focus, selection, caret, and
  pointer target checks passed on the final keyed layout after menu transitions.
- The meaningful layout regression covers 800/320-pixel widths and 16/32-pixel
  fonts with pending completion, submission, readiness, long error, and menu
  states. Editor bounds, draft, and caret remain equal. All-target Clippy and
  formatting pass. Native submission status is short-lived; its geometry is
  covered directly by the renderer layout regression rather than timing capture.
- Editor children are keyed so inserting/removing suggestions preserves the
  native input widget's focus and drag state. This closes the shared-layout
  concern without changing shell input policy or introducing dependencies.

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
