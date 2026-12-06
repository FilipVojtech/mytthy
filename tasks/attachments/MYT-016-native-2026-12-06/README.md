# Partial installed usability evidence · 2026-12-06

These runs used the installed preview RPM binary SHA256
`4e955d16cdd22766019916e0a9978efa6990bb0604da3d9ae3208a5d45dccc13`
in the clean Fedora 45 runtime root, inside private KWin native Wayland.

- `completion/`: command navigation/acceptance, space/Unicode path and option
  completion passed. No-match screenshot visually confirms feedback and unchanged
  draft. The run then stopped on a harness assertion: copying an empty selection
  leaves the old clipboard value. This was corrected by typing a probe after
  dismissal to establish the draft was empty; see the next run.
- `empty-whitespace/`: empty and whitespace app-owned menus/dismissal passed.
  The run then stopped on another harness synchronization assumption: clipboard
  editing is unavailable while an external completer owns foreground input.
  The timeout screenshot remained correct. Reading the draft after readiness
  returned fixed the assertion; see recovery-input.
- `recovery-input/`: timeout/error visibility, late reply/retry, builtin-completer
  cancellation/retry, foreground typed/pasted input and interruption, Unicode
  multiline clipboard/caret edit, and separate minimal-Zsh completion passed.

Per-run `results.json` preserves both passing results and stopped assertions;
these are partial verification records, not a declaration that MYT-016 passed.
No observed failure was established as an application defect. The copied OMZ
fixture used configured standard `robbyrussell` theme and `git` plugin, with update
checks disabled and private cache/custom/history paths. Personal rc/history files
were not sourced or retained. Native controller cleanup ended each session.
