# Working on mytthy

## Task workflow

- Resolve uncertainty using the available evidence. If the request is still unclear or you are unsure how to proceed, ask a focused clarifying question before acting on an assumption.

- Before planning or implementing, read [PLAN.md](PLAN.md), check **Current work** to coordinate with other agents, and read the linked task. Use requirement IDs and acceptance criteria to define scope.
- Keep one Markdown file per task in `tasks/`. Name development tasks `MYT-###-short-issue-name.md` and bug reports `MYT-BUG-###-short-issue-name.md`. Number each series independently, using the next unused three-digit number; start bug reports at `MYT-BUG-001`. Use a lowercase hyphenated title and keep the issue code stable.
- For each reported bug, create a bug task and link it under the roadmap milestone responsible for the affected behavior in `PLAN.md`. Record the reported behavior, expected behavior, and available reproduction steps in the task description, with testable acceptance criteria for the fix.
- When triaging a bug, consider refinements to the current solution, including UI changes, and inspect relevant planned tasks for an overhaul or future implementation that could resolve it. Record supported solution options and task dependencies in **Dev notes**, and use them to guide roadmap placement. Keep the bug open until its acceptance criteria pass, including when a planned task is expected to resolve it.
- Start each task file with a level-one heading containing the issue code and title. Use these level-two headings in order: **Description**, **Acceptance criteria**, **Related requirements**, **Conclusion** when closing the task, and **Dev notes** when needed. List testable checks under Acceptance criteria and requirement IDs under Related requirements. Summarize the outcome and any handoff under Conclusion. Use Dev notes for dependencies, decisions, verification results, and remaining work.
- Link each task under its milestone in `PLAN.md`. When starting work, list the task link and its focus under **Current work**, one entry per task. Update the focus or name the blocker as work changes. Keep handoff details in the task file.
- Record what passed and what remains in the task file. Check off the milestone entry when acceptance criteria pass. Remove the **Current work** entry when work completes or pauses. When empty, write “No roadmap task is in progress.”

## Implementation and verification

- Prefer pure Rust crates that need no separately installed application-specific system libraries. Check native and transitive dependencies before adding a crate and document any required exception under NFR-5.

- Keep diffs focused, follow nearby conventions, and limit lockfile changes to dependencies needed for the task.
- Keep blocking terminal I/O off the UI thread. Surface shell launch and PTY failures with enough detail to diagnose them.
- Use comments for contracts, invariants, and rationale that are hard to infer from code.
- Before changing saved settings or shell integration, identify the formats and behaviors to preserve. Verify them alongside the new behavior.
- Check existing coverage and run the smallest test set that exercises the change. Run relevant manual checks, including affected terminal interactions on KDE Plasma Wayland.

## Documentation

- Keep setup, build, and run instructions in `README.md`. Update `PLAN.md` when requirements, milestones, or lasting product decisions change. Record decision rationale there.
- Update this file when guidance becomes stale or agents need a lasting rule. Document repository conventions and invariants, including platform constraints, generated files, and behavior to preserve.
- Add a short component map as the architecture takes shape. Name entry points and allowed dependencies between layers. Feasibility prototypes live under `src/` on the `prototype` branch.
- Refer to the performance reference machine by role. Keep exact hardware specs out of tracked files.
- Write instructions directly. Omit phrases like “once it exists” unless they tell contributors when or how to act.

## Component map

- `src/main.rs` starts the default Iced frontend under `src/iced_frontend/`.
  The frontend owns window events and text rendering. Its session module
  bridges the UI to Alacritty's PTY worker and terminal grid. Keep the PTY
  worker independent of widget code.
- `src/iced_frontend/mod.rs` owns tab identity, worker routing, and settings
  application. `grid.rs` owns grid rendering, selection, and clipboard
  gestures. `settings_view.rs` supplies settings controls and draft validation.
- `src/command_input.rs` owns the shared draft and submission transaction.
  `src/iced_frontend/command_editor.rs` supplies the native editor.
  `shell_adapter.rs` and `zsh/` implement Zsh readiness and acknowledged
  submission over a private per-session control channel.
- `src/bin/mytthy-gtk.rs` is the optional GTK4/VTE reference from MYT-007.
- `src/lib.rs` exposes shared policy such as `src/session.rs` and
  `src/settings.rs`. Keep those modules independent of frontend and
  terminal-engine types so they build with frontend features disabled.
- `packaging/rpm/` builds the default frontend preview RPM and records its
  source, executable checksum and dependency audit. Generated `dist/` output
  stays out of Git; preserve candidate artifacts before deleting job worktrees.
- `tools/verification/` supplies developer-only native KWin test helpers.
  Run them on a private compositor with disposable settings and history.
  Keep fault injection and protocol logging out of release performance runs.
