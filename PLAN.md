# Terminal emulator plan

Build a responsive terminal emulator with graphical settings and familiar mouse and keyboard behavior. The initial environment is Fedora Linux with KDE Plasma on Wayland, using Zsh with Oh My Zsh.

## Current work

No roadmap task is in progress.

## Functional requirements

| ID | Requirement | Priority |
| --- | --- | --- |
| FR-1 | New sessions use the user's configured default shell after a shell change without requiring a new terminal profile. Verify with Zsh and Oh My Zsh. | Core |
| FR-2 | Provide a graphical settings page. | Core |
| FR-3 | Support click-and-drag text selection in terminal output. | Core |
| FR-4 | Drag an existing tab to the desired position to create a split pane there. | Nice to have |
| FR-5 | Handle Ctrl+C according to the shell state and text selection. | Core |
| FR-6 | At supported shell prompts, edit commands in an app-owned buffer with click-to-position on plain and wrapped input. A drag still selects text. Submit the buffer through a shell adapter. | Core |
| FR-7 | Support keyboard navigation forward and backward across word and CamelHumps boundaries in shell input, such as between `parse`, `Shell`, and `Input` in `parseShellInput`. | Nice to have |
| FR-8 | Offer optional desktop-specific frontends that share terminal behavior and settings with the default neutral frontend. | Low |
| FR-9 | Group submitted commands and their output into one block per command at supported shell prompts. | Nice to have |
| FR-10 | Save commands as favorites and run them from a list. | Nice to have |
| FR-11 | Provide a graphical editor for scheduling commands as cron jobs. | Nice to have |

## Non-functional requirements

- **NFR-5 · Dependency independence.** Prefer pure Rust crates that build through Cargo without separately installed application-specific system libraries. Use Iced with Wayland-only tiny-skia and Alacritty for the default frontend. Linux PTYs, the Wayland compositor, and the user's configured shell are part of the supported environment. Release packages must bundle application runtime dependencies or resolve them automatically during installation.

- **NFR-4 · Native Wayland.** Run as a native Wayland client without an X11 or XWayland fallback. Use modern Wayland and desktop protocols for the integrations the app needs. Verify each shipped feature on native Wayland, with Fedora KDE Plasma as the first reference environment.

- **NFR-1 · Performance.** Keep startup, typing, scrolling, tab switching, and opening settings responsive on the reference machine, the developer's current computer. Use the same machine for baseline and prototype measurements. Record timings and memory use independently of the machine's hardware identifiers.
- **NFR-2 · Usability.** Make settings easy to find and use. Launch the configured shell without requiring manual profile setup, and make mouse text selection and clipboard behavior predictable.
- **NFR-3 · KDE Plasma window integration.** The optional Plasma frontend in MYT-023 respects user-configured Plasma window behavior on Wayland. At minimum, the title bar must reflect the user's choice and order of buttons on either side, including Close, Minimize, and Keep Above Others. Each button must perform the corresponding window action. The toolkit may delegate decorations to KWin or draw its own. For toolkit-drawn decorations, the toolkit must either honor these settings directly or expose enough control over button layout and window actions for the app to implement the integration. Track additional Plasma integrations as they are identified.

## Roadmap

The first release targets local terminal use on Fedora KDE Wayland. Each milestone lists its tasks and exit criterion. Task files contain acceptance criteria and development notes. Feasibility prototype code lives under `src/` on the `prototype` branch.

### 1. Establish feasibility

- [x] [MYT-001 Measure Tabby baseline](tasks/MYT-001-measure-tabby-baseline.md)
- [x] [MYT-002 Prototype shell state detection](tasks/MYT-002-prototype-shell-state-detection.md)
- [x] [MYT-003 Evaluate toolkit and terminal engine](tasks/MYT-003-evaluate-toolkit-and-terminal-engine.md)
- [ ] [MYT-005 Set performance targets and settings scope](tasks/MYT-005-set-performance-targets-and-settings-scope.md) · Deferred
- [x] [MYT-006 Prototype app-owned command input](tasks/MYT-006-prototype-click-to-position.md)

**Exit criterion.** The prototype demonstrates all three FR-5 cases on the reference machine. The plan records the stack choice.

**Closed · 2026-11-17.** MYT-002 verified the three FR-5 paths in a PTY harness on the reference machine with simulated selection and clipboard. MYT-006 verified selection and copy on native Wayland, idle draft clearing without a selection, and foreground interruption with text selected. The app-owned prototype forwards Ctrl+C to the PTY after clearing an unselected idle draft. MYT-003 records GTK4 + VTE as the provisional stack. Carry production integration and Wayland checks into MYT-007 and MYT-009 through MYT-011. MYT-005 remains deferred.

### 2. Build the core terminal

- [x] [MYT-007 Build PTY terminal window](tasks/MYT-007-build-pty-terminal-window.md)
- [x] [MYT-028 Evaluate a Rust-native default frontend](tasks/MYT-028-evaluate-rust-native-default-frontend.md)
- [x] [MYT-029 Integrate the Rust-native PTY window](tasks/MYT-029-integrate-the-rust-native-pty-window.md)
- [x] [MYT-008 Launch the configured shell](tasks/MYT-008-launch-the-configured-shell.md)
- [x] [MYT-009 Support mouse selection and clipboard](tasks/MYT-009-support-mouse-selection-and-clipboard.md)
- [x] [MYT-010 Implement context-sensitive Ctrl+C](tasks/MYT-010-implement-context-sensitive-ctrl-c.md)
- [x] [MYT-011 Implement app-owned command input](tasks/MYT-011-implement-click-to-position.md)
- [x] [MYT-030 Implement command completion](tasks/MYT-030-implement-command-completion.md)
- [x] [MYT-BUG-001 Fix empty-input completion](tasks/MYT-BUG-001-fix-empty-input-completion.md)
- [x] [MYT-BUG-002 Prevent status-message layout jumps](tasks/MYT-BUG-002-prevent-status-message-layout-jumps.md)
- [x] [MYT-012 Add independent terminal tabs](tasks/MYT-012-add-independent-terminal-tabs.md)
- [x] [MYT-013 Build graphical settings](tasks/MYT-013-build-graphical-settings.md)

**Exit criterion.** The app runs locally and satisfies FR-1, FR-2, FR-3, FR-5, and FR-6.

### Completed milestone 2 bug-fix batch

MYT-BUG-001 and MYT-BUG-002 were verified and merged into `dev` at
`af61d2a`. The 2026-12-06 coordination review confirmed both implementation
tips (`0dfa759` adapter and `6e8d704` frontend) are ancestors of `dev`.
Completed implementation worktrees are removed; the primary checkout and
the previous coordinator checkout are retained.

| Order | Job | Ownership and outcome |
| --- | --- | --- |
| 1 | Reproduce and choose scope | Configured Oh My Zsh reproduced blocked completion replies; native geometry captured suggestion-related editor movement. Reporter screenshot and persistence report were treated as separate evidence. |
| 2 | Isolate completion and bound recovery | Adapter owner scoped native menu selection off and added a five-second deadline. Frontend owner retained matching errors across transient readiness loss. The existing completion request/result interface was preserved. |
| 3 | Stabilize feedback layout | One frontend owner controlled command_editor.rs and mod.rs. Suggestions precede a keyed editor; a fixed, scrollable feedback region handles wrapping and enlarged fonts. |
| 4 | Verify and integrate | Focused regressions, Clippy, formatting and native KDE Plasma Wayland checks passed as recorded in the bug tasks. Adapter ancestry was integrated before the combined frontend branch was merged into dev. |

Consultation with Bug reporter chat `01a228fa-0383-7ed3-9426-5801ea2e48ea`
informed reproduction, evidence distinctions, local fixes, UI refinements,
and shared-file ownership. The 2026-12-06 read-only follow-up found no newer
reports. Source review found no material correctness issue. Historical task
checkpoints describe earlier states; the conclusions and final verification
records govern closure.

The native captures and harnesses formerly under `/tmp` are no longer
available. This review reused the recorded passing checks and implementation
handoff; it did not rerun runtime verification. Final bug notes do not explicitly
enumerate fresh post-fix native path, no-match, or foreground-program results.
Carry those spot checks into MYT-016 alongside the closed bug regressions.
MYT-011/MYT-030 remain implementation references; no planned overhaul is a
prerequisite or replacement for these fixes.

### 3. Verify and release the first build

- [ ] [MYT-014 Verify terminal lifecycle](tasks/MYT-014-verify-terminal-lifecycle.md)
- [ ] [MYT-015 Verify release performance](tasks/MYT-015-verify-release-performance.md)
- [ ] [MYT-016 Verify release usability](tasks/MYT-016-verify-release-usability.md)
- [ ] [MYT-018 Package and verify first release](tasks/MYT-018-package-and-verify-first-release.md)

**Exit criterion.** The first build installs and passes core acceptance checks and verifies responsiveness under NFR-1 on Fedora KDE Wayland.

### 4. Expand features and distribution

- [ ] [MYT-019 Preview and create splits from tabs](tasks/MYT-019-preview-and-create-splits-from-tabs.md)
- [ ] [MYT-020 Move live sessions into splits](tasks/MYT-020-move-live-sessions-into-splits.md)
- [ ] [MYT-021 Measure split pane responsiveness](tasks/MYT-021-measure-split-pane-responsiveness.md)
- [ ] [MYT-022 Add CamelHumps navigation](tasks/MYT-022-add-camelhumps-navigation.md)

- [ ] [MYT-023 Add desktop-specific frontends](tasks/MYT-023-add-desktop-specific-frontends.md)
- [ ] [MYT-024 Package for Flatpak](tasks/MYT-024-package-for-flatpak.md)
- [ ] [MYT-025 Group terminal output by command](tasks/MYT-025-group-terminal-output-by-command.md)
- [ ] [MYT-026 Save and run favorite commands](tasks/MYT-026-save-and-run-favorite-commands.md)
- [ ] [MYT-027 Edit scheduled commands](tasks/MYT-027-edit-scheduled-commands.md)

**Exit criterion.** Each selected feature passes its checks. If FR-4 is selected, verify live split session responsiveness under NFR-1.

## Decisions

- Apply NFR-1 during implementation and verification. Use the MYT-001 baseline where measurement methods are comparable. Define the initial settings controls in MYT-013. Revisit MYT-005 if numeric release targets are needed.

- Planned features can appear in their intended menus, toolbars, or settings pages as disabled controls. Label features under active development **WIP** (Work in Progress) and features awaiting implementation **TBA** (To Be Added). Enable each control when its acceptance criteria pass.

- Use the current computer as the performance reference because Tabby's UI feels sluggish on it.
- Preserve foreground command interrupt behavior even when terminal text is selected.
- Defer drag-to-split from the first milestone. It remains a nice-to-have.

- Ship one neutral frontend first and keep it usable on every supported desktop. Keep shared session and settings policy independent of GUI toolkit types so optional desktop-specific frontends can reuse it. Verify the terminal engine boundary in the initial implementation under MYT-007.

- Prototype the neutral frontend with GTK4 + VTE. If VTE prevents the required terminal input behavior or reusable terminal state becomes a deciding factor, compare `alacritty_terminal` and `libghostty-vt` in the same custom frontend.

- Use Iced with Wayland-only tiny-skia and `alacritty_terminal` for the MYT-029 migration. MYT-028 verified the GUI and terminal engine separately and built without separately installed application-specific libraries. MYT-029 verified the integrated PTY window on KDE Plasma Wayland and made Iced the default. Keep GTK4/VTE available as an optional reference.
