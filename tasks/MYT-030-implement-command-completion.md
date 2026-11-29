# MYT-030 Implement command completion

## Description

Add completion to the app-owned command editor from MYT-011. Use a shared completion interface with specialized providers for shell, format, or application behavior.

## Acceptance criteria

- Define the initial completion sources, supported shells, and interaction before implementation.
- Verify which published completion formats and mechanisms the selected sources use. Use a shared parser where a common declarative format covers them and specialized providers where needed.
- Verify that candidates correspond to the current buffer and caret position. Accepting a candidate replaces the intended text and preserves surrounding input.
- Verify completion can be requested, navigated, accepted, and dismissed without submitting a command or sending completion input to a foreground program.

## Related requirements

- FR-6 · App-owned command input
- NFR-4 · Native Wayland
- NFR-5 · Dependency independence

## Conclusion

Command, path, and option completion passed the integrated and native Wayland
acceptance checks. Coverage follows the installed Zsh completion definitions.

## Dev notes

- Depends on MYT-011 for the editable buffer and shell-state boundary.
- Agreed scope includes command names, file/directory paths, and command options, with Zsh first. Tab requests suggestions, arrow keys navigate, Enter accepts a candidate without submitting, and Escape dismisses. History search remains separate. Verify the native Zsh completion system as the source of command-specific options, including examples such as git --ver and ls --a.

### Implementation and verification

- The agreed first completion release uses the Zsh completion system for
  command names, paths, and command-specific options. Tab requests a list,
  arrows or Tab navigate, Enter accepts a candidate into the draft, and
  Escape dismisses. Accepted text stays editable until a subsequent Enter
  explicitly submits the command. History search remains separate.
- Zsh completion definitions are executable shell functions, including
  `_arguments`, `compadd`, and specialized command completers. They do not
  share a declarative format suitable for a general shared parser. The
  specialized Zsh provider reuses native menu completion and receives exact
  replacement buffers and caret positions through the session control
  channel. The shared request/candidate types are independent of the GUI.
  See the [Zsh completion system](https://zsh.sourceforge.io/Doc/Release/Completion-System.html)
  and [completion widgets](https://zsh.sourceforge.io/Doc/Release/Completion-Widgets.html).
- Requests carry a session prompt generation, buffer snapshot, caret byte
  offset, and request identity. The UI ignores replies after edits, caret
  movement, tab changes, dismissal, or lost prompt readiness. Acceptance
  revalidates the snapshot and preserves surrounding text. Candidate caret
  offsets account for UTF-8 and multiline editor positions.
- Suggestions are capped at 128 native matches. Shell substitution contexts
  return no matches to avoid expansion while completing app-owned drafts.
  Command-specific coverage follows the installed Zsh completion definitions.
- The integrated build passed all 16 tests and Clippy with warnings denied.
  Focused tests cover stale caret and prompt replies, dismissal, Unicode
  replacement, and native suffix/caret conversion. No dependencies were added.
- Actual native KWin Wayland keyboard and clipboard checks passed `git --ver`
  to `git --version`, `ls --a` to `ls --all`, a quoted filename containing
  spaces, and replacement in the middle of a buffer while keeping its suffix.
  Enter accepted the candidate without executing a command before the next
  explicit submission. Arrows and Escape preserved the draft, and foreground
  `cat` received normal PTY input. Disposable shell startup/history and XDG
  directories kept verification isolated. The menu layout was captured and
  inspected after using the available width for candidate labels.
