# MYT-015 Verify release performance

## Description

Measure the stable release candidate on the reference machine using the MYT-001
workloads. Investigate regressions and assess responsiveness under NFR-1.

## Acceptance criteria

- Build the default release binary with locked dependencies. Record revision,
  build/features, instrumentation, desktop/session/software versions, viewport,
  font, shell configuration, cache policy, workload and sample counts. Keep exact
  reference hardware specifications out of tracked files.
- Measure startup, idle process-tree PSS, typing, scrolling, tab switching and
  opening settings. Record repeated runs and variation, including observations
  under sustained output. Retain raw data and reproducible measurement instructions.
- Compare with MYT-001 only when start/stop events and observation methods are
  comparable. Label incomparable results separately and explain endpoint changes.
  Never treat screenshot-dominated typing/scrolling as physical input latency or
  claim a speedup by comparing it directly with Wayland commit measurements.
- Investigate freezes, sustained stalls, memory growth across repeated session
  cycles and material regressions. Record findings, fixes and affected rechecks.
- Complete a documented responsiveness review with results and residual concerns.
  User selected measurements plus responsiveness review on 2026-12-06; numeric
  release targets are not required. MYT-005 remains deferred, and any new numeric
  thresholds must be labelled proposals and approved before becoming release gates.

## Related requirements

- NFR-1 · Performance on the reference machine.
- NFR-4 · Measurements on the native Wayland frontend.

## Dev notes

### Execution ownership and dependencies

- Batch 3 in [MYT-018](MYT-018-package-and-verify-first-release.md#proposed-batches).
  Performance agent owns this task and measurement scripts/data. It reports
  regressions to the relevant code owner; no uncoordinated frontend edits.
- Depends on integrated MYT-014 fixes, MYT-016 usability checks and package build
  inputs being stable. Reserve the reference desktop exclusively: no concurrent
  builds, native harnesses or other agent workloads during measurements.
- MYT-001 supplies workloads; MYT-029 supplies a separate historical measurement
  method. MYT-005 is not a dependency. Final MYT-018 verifies the same candidate;
  changes affecting code/build flags/dependencies trigger relevant remeasurement.

### Measurement protocol

- Proposal for sampling: three fresh-process runs; ten typing, wheel and tab
  events per run as in MYT-001, with enough extra samples to investigate outliers.
  These sample counts are a protocol, not performance thresholds. Use a monotonic
  clock, record observation overhead and avoid subtracting it as a latency estimate.
- Startup: MYT-001 timed spawn to usable toolbar, not shell readiness. Record both
  usable-window and ready-shell endpoints separately for mytthy. The app opens a
  shell immediately, so explicitly discuss the workload difference. OS file cache
  stayed intact in the baseline; do not call this disk-cold startup.
- Idle memory: one ready shell, five-second settling period, sum smaps_rollup PSS
  for the app and descendants including the shell; document any inaccessible PIDs.
- Typing: `abcdefghij` at the prompt with baseline pacing. Scrolling: clear draft,
  submit `seq 1 5000`, wait 1.5 seconds, then ten upward wheel events equivalent
  to the baseline displacement with 150 ms between measurements; verify scrollback
  actually moves. Record app-owned input versus terminal-echo differences.
- Tabs/settings: two ready shell tabs, alternate ten switches; time release to
  active destination readiness, and settings control release to usable settings.
  DOM readiness in Tabby and native content commits differ; quantify or label
  the difference instead of silently comparing numbers.
- Prefer lower-overhead client-event-to-content-bearing wl_surface.commit timing
  for native interaction measurements, validating that the commit contains the
  intended change. This excludes input delivery before receipt and display
  presentation. Keep instrumented results separate from unmodified package
  observations and document instrumentation cost. MYT-029 used this method;
  recreate/validate the harness rather than assuming old /tmp tooling survives.
- A direct Tabby comparison requires a common observable endpoint and instrumentation
  for both apps; if unavailable, report historical MYT-001 and new native results
  in separate tables. Do not block useful new measurements on a forced comparison.

### Planning checkpoint · 2026-12-06

- Read MYT-001 methods/results and deferred MYT-005. Baseline idle screenshots
  cost roughly as much as typing/scrolling observations, limiting comparisons.
- Read and consulted Plan roadmap part 2 batches chat
  `01a1ea0b-c003-7c10-bcce-257cce601be3` on local. Adopted its warning about
  incompatible endpoints and its recommendation to isolate performance runs.
  Verified MYT-029 records content-bearing Wayland commit timing under sustained
  output; those historical values are context, not current release measurements.
- No performance measurements or runtime checks ran during planning. Next owner
  must record results and unresolved concerns before requesting release signoff.

### Execution handoff · 2026-12-06

- Not started. MYT-014 passed and is integrated; MYT-016 has partial fresh
  installed coverage but remaining acceptance blocks the performance batch.
  User selected measurements plus responsiveness review and kept MYT-005 deferred.
- Private default-build RPM and scripts are integrated under MYT-018. Its installed
  executable matches the lifecycle-tested checksum; identify/freeze the final
  candidate again after any remaining usability fixes.
- Account reached 95% five-hour usage (5% remaining), the user's revised wrap-up
  threshold. Next: finish MYT-016, check usage, reserve the reference environment
  exclusively, then follow this task's comparable-endpoint protocol. No new
  measurements, performance claims or thresholds were produced in this execution.
