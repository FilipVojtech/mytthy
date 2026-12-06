# MYT-018 Package and verify first release

## Description

Package the first release for Fedora KDE Plasma Wayland, automatically resolving
application dependencies. Document installation, launch, controls and limitations,
then verify the installed artifact on a clean supported desktop.

## Acceptance criteria

- Record the chosen format, supported environment/architecture and shipped feature
  inventory. Build a reproducible release artifact from an identified dev revision
  with locked dependencies and record its checksum and build/package instructions.
- Audit Cargo features, transitive native dependencies, ELF dependencies and
  libraries loaded at runtime. Default release uses Iced with Wayland-only tiny-skia
  and Alacritty. Exclude X11 fallback and application-specific host setup; document
  any dependency exception under NFR-5 before adopting it.
- On a clean supported Fedora KDE Wayland desktop without Rust/build dependencies,
  install the RPM through dnf and verify all application runtime dependencies are
  automatically resolved. Include dynamically loaded Wayland/cursor/xkbcommon
  libraries in the audit; ELF linkage alone is insufficient. Verify shell startup,
  desktop launch and command-line launch from the installed paths.
- Verify every shipped feature on native Wayland against the installed artifact,
  using MYT-014 lifecycle and MYT-016 usability matrices and MYT-015 performance
  review. Prove native backend/no XWayland fallback with recorded session/client
  evidence. Record clean environment, package versions, artifact checksum and results.
- Verify settings persistence across reinstall/upgrade where applicable, removal
  without deleting user configuration, desktop metadata and useful launch errors.
  Preserve normal host shell/startup/history behavior without manual profile setup.
- Update README.md installation, launch, controls, troubleshooting, supported scope,
  dependency handling and known limitations; reconcile implemented features currently
  described as planned. Keep build instructions separate from end-user installation.
- Close only after MYT-014/015/016 pass on the final candidate, installation and
  installed-feature checks pass, and remaining release decisions are recorded.
  Publishing/uploading/tagging is a separate final release action after review.

## Related requirements

- FR-1, FR-2, FR-3, FR-5, FR-6 · Installed core feature acceptance.
- NFR-1, NFR-2 · Responsive and usable release.
- NFR-4 · Every shipped feature verified on native Wayland.
- NFR-5 · Bundle or automatically resolve application runtime dependencies.

## Dev notes

### Release decisions

- First-release format was open at planning start. User selected **Fedora RPM with
  dependencies resolved by dnf** on 2026-12-06. A Cargo build or bare binary is not
  installation acceptance. Validate package feasibility/runtime dependency mapping
  during Batch 2; bring any inability to meet NFR-5 back as a concrete decision.
- User selected documented measurements plus responsiveness review for MYT-015.
  MYT-005 remains deferred. No newly invented numeric performance gate is approved.
- Approved shipped scope: default Iced frontend only; GTK4/VTE remains an optional
  development reference. If another frontend/feature is shipped, expand dependency
  audit and native feature verification before release. Splits and other Part 4
  features remain deferred; MYT-024 is additional Flatpak distribution after this
  release, not a prerequisite or a substitute for RPM acceptance.
- Approved candidate: MIT-licensed Iced-only 0.1.0 preview for Fedora 45 KDE Plasma
  Wayland x86_64. Prepare a downloadable RPM after release acceptance; the current
  candidate remains private and unsigned. Signing policy and final artifact delivery
  location still need a publication decision. The later MIT decision supersedes
  the earlier private-while-license-undecided preflight notes below.

### Proposed batches

User authorized execution on 2026-12-06 and accepted Iced-only scope, a 0.1.0
preview RPM download and initial support limited to the verified reference
environment. Signing remains open; prepare an unsigned local candidate for review.
Record concrete owner assignments at each batch checkpoint.

| Batch | Jobs and owners | Dependencies and exit |
| --- | --- | --- |
| 0: establish candidate | Coordinator verifies checkout/ancestry, consultation, task scope, file ownership, usage and release choices. | Planning complete; before execution recheck dev/worktrees and record starting SHA. Preserve these planning edits in the agreed baseline before worker branches. |
| 1: lifecycle | Lifecycle agent executes MYT-014; coordinator integrates shared-file changes and reviews. | Start from agreed dev. Exit: failure/resize/output/close matrix passes, focused checks pass, evidence saved, branch integrated into dev. |
| 2: usability and package preparation | Usability agent executes MYT-016; packaging agent prepares RPM recipe, dependency audit and README under MYT-018. | Both start from Batch 1 dev. Work may run in parallel with disjoint files; only usability uses native test desktop. Exit: usability passes; RPM builds and install instructions/dependency mapping are reviewable; integrate both into dev. |
| 3: performance | Performance agent executes MYT-015 on the stable candidate; others pause competing workloads. | Batch 2 integrated and release build inputs frozen. Exit: reproducible data, endpoint caveats and responsiveness review recorded. Fix regressions through owners, integrate, and rerun affected checks before advancing. |
| 4: installed release gate | Packaging agent installs exact candidate RPM on a clean supported desktop; lifecycle/usability owners assist serially. Coordinator reviews final evidence. | MYT-014/015/016 pass. Exit: dependency-complete installation, full shipped-feature native matrix, installed responsiveness review, documentation and checksum/revision linkage pass. Integrate final records into dev and clean completed job worktrees. |

- Development checks are not sufficient for Batch 4. Replay the native matrices
  using the installed paths and actual dependency environment. Use the same binary
  checksum as measured where possible; otherwise record why and repeat affected
  performance measurements. Any runtime/build/dependency change invalidates affected
  earlier results. Documentation-only changes need document/link checks.
- A failing prerequisite pauses downstream final verification, not independent
  investigation. Record bugs and resolve them in dependency order. Do not waive
  failed acceptance silently or close a task solely because code is merged.

### Shared-file ownership and integration

- Coordinator exclusively owns PLAN.md, AGENTS.md, Cargo.toml/Cargo.lock,
  `src/iced_frontend/mod.rs` and shared policy changes unless ownership is explicitly
  transferred before dispatch. Agree interfaces first, especially lifecycle updates,
  stable tab identity, prompt generation and completion request/result contracts.
- Lifecycle owner: MYT-014 and `src/iced_frontend/session.rs`. Usability owner:
  MYT-016, `command_editor.rs`, `grid.rs`, `settings_view.rs` as agreed. Adapter/Zsh
  files have no concurrent editor; assign one owner before any fix. Performance
  owner: MYT-015, measurement tooling/data. Packaging owner: MYT-018, packaging
  files, desktop assets and README.md. Other task owners submit amendments to the
  packaging owner/coordinator rather than concurrently editing this file.
- Use one codex/ branch and isolated worktree per implementation job under
  `/home/falcon/.codex/worktrees/<job>/mytthy`, attached to its chat. Branch each
  batch from the same recorded integrated dev commit; never mutate another job's
  checkout. Native test desktop and performance reference have one owner at a time.
- At dispatch list each active task/focus in PLAN.md Current work; update blockers
  as they arise. Each owner records checks/results/handoff in its task. Coordinator
  reviews diffs and proportional tests, merges completed branches into dev in
  dependency order, resolves shared notes, confirms ancestry, then removes only
  clean completed worktrees. Do not delete the checkout attached to an active chat;
  relocate/finish that chat first. Keep incomplete worktrees with an explicit handoff.
- Integrated batch checks: formatting, affected tests, Clippy with warnings denied,
  GUI-free library check and locked release build for the default feature set.
  Suggested commands: `cargo fmt --check`, `cargo test --locked`,
  `cargo clippy --locked --all-targets -- -D warnings`,
  `cargo check --locked --no-default-features --lib`, `cargo build --locked --release`.
  Start with narrower tests during fixes. Do not enable GTK/all features for the
  default release unless shipped scope changes. Audit the resolved feature tree
  for native dependencies and absent X11 fallback in the actual artifact.

### Capacity and durable checkpoints

- Check account usage before every substantial batch and at meaningful checkpoints;
  account limits are shared. Planning check was 13% five-hour / 2% weekly used.
  User updated the capacity policy during execution: begin wrapping up at 5%
  remaining (95% used) in the five-hour window, replacing the earlier 85% reserve.
  Save a durable checkpoint/results/next steps before reaching the limit, and
  checkpoint earlier if consumption rises quickly. This is a coordination policy,
  not a product target.
  Do not reset limits or spend credits automatically.
- Save a durable checkpoint after reproduction, each verified/integrated batch,
  candidate freeze, and installed gate, plus before pausing for capacity/blockers.
  Record branch/SHA/worktree, owned files, exact commands and pass/fail results,
  artifact paths/checksums, decisions, remaining gaps and next action in task Dev
  notes. Keep compact non-sensitive evidence/scripts/data in tracked task attachments
  or a durable release evidence location; do not rely only on /tmp. Keep exact
  hardware identifiers and private shell content out of tracked evidence.
- On completion or pause remove Current work entries; check milestone boxes only
  when acceptance passes and add Conclusion then. Preserve uncommitted user work.

### Checkout and consultation handoff · 2026-12-06

- Started clean on primary dev e845c6e, equal to local origin/dev (no remote fetch).
  Both bug tips 0dfa759/6e8d704 and merge af61d2a are ancestors. Completed worker
  worktrees are absent. Retained coordinator checkout is clean, detached at af61d2a;
  retain it while attached to its chat. No implementation worktree was created here.
- Read and messaged Plan roadmap part 2 batches chat
  `01a1ea0b-c003-7c10-bcce-257cce601be3` on local. Adopted integrated stack and
  per-tab ownership, background PTY architecture, completed integration and retained
  checkout warning. Confirmed against Git/Cargo/session source. Adopted its release
  gaps (current lifecycle rerun, isolated performance, runtime dependency audit,
  installed candidate checks, README refresh), which define Batches 1–4.
- Read and messaged Bug reporter chat `01a228fa-0383-7ed3-9426-5801ea2e48ea`
  on local. No newer reports; adopted its evidence distinctions and missing explicit
  fresh path/no-match/foreground checks into MYT-016. Closed bug acceptance records
  remain historical evidence; native /tmp captures/harnesses are unavailable.
- Older open/unmerged notes conflict with current ancestry and final task records;
  current e845c6e reconciliation governs. Neither consulted chat nor this planning
  pass reran runtime checks. Source review confirms default Iced Wayland tiny-skia
  and Alacritty and runtime Wayland/xkbcommon needs, not release-package acceptance.
- Planning only: four task plans updated; no application source, package recipe,
  tests, native sessions or release artifacts changed/created. Next action after
  user review is Batch 0 preflight and preserving the plan in the execution baseline.

- Final planning checkpoint: document links/task headings and `git diff --check`
  passed. Usage was 18% five-hour / 3% weekly used. Changes are uncommitted in the
  primary dev checkout for review; Current work is cleared because planning is
  complete and execution has not started. All four milestone entries stay open.

### Execution preflight · 2026-12-06

- User accepted the proposed release scope and authorized the batches. Primary
  dev still has only this chat's five planning-file edits on e845c6e. Preserve
  them in the baseline before starting worker worktrees. Usage: 19% five-hour,
  3% weekly. Coordinator owns shared files and integration; MYT-014 starts first.

- Release scope clarified during preflight: current reference desktop is Fedora
  45 KDE Plasma Wayland x86_64 (older Fedora 44 records are historical). User
  requested keeping the candidate private while deciding the project license.
  Do not invent a project license, publish/upload the RPM, or treat provisional
  package license metadata as a license grant. Signing also remains unresolved.
- Rootless Podman namespace creation failed; direct mapped-root user namespaces
  work. Investigate disposable dnf installroot verification instead of changing
  host packages. This is a tooling limitation, not installation acceptance.

- Packaging environment checkpoint: downloaded/extracted rpm-build 6.1.0 under
  `/tmp/mytthy-rpm-tools/root` without host installation; rpmbuild runs against
  host RPM libraries. Created `/tmp/mytthy-cleanroot` with Fedora 45 base/shell
  packages using mapped-root unshare and dnf. Initial base setup scriptlets failed
  with SELinux exec-label EPERM (reported as interpreter status 127). Re-running
  setup with `--setopt=tsflags=nocontexts` succeeded; `dnf check` then passed.
  User-namespace tests cannot validate normal SELinux labelling. No Rust/Cargo,
  libwayland-client or libxkbcommon is installed in that root. It is an isolated
  runtime-dependency test environment, not yet a complete clean KDE desktop.
- Dependency source review: default resolved winit features are Wayland-only,
  iced_tiny_skia is selected, and the default Cargo tree has no x11-dl, GTK/VTE4
  or wgpu packages. This complements, not replaces, final binary/runtime auditing.
  Fonts are another runtime input to audit for the clean-root package.
- Capacity checkpoint after setup: 33% five-hour / 5% weekly used. MYT-014
  native harness reconstruction is in progress; no downstream gate is complete.

### RPM preparation checkpoint · 2026-12-06

- Packaging agent owns this task, README.md, packaging/rpm and the dist ignore rule
  on codex/myt-018-rpm. Independent recipe/dependency preparation started early at
  baseline 7e67830 while lifecycle native work continued; final integration and
  installed acceptance still depend on the integrated lifecycle/usability candidate.
  Merged coordinator MIT decision 1257a81 before building the MIT package.
- Added `packaging/rpm/build_private_rpm.py` and spec, desktop launcher/SVG icon,
  private-candidate notice and installed-root wrapper. Default build uses locked
  Iced-only release compilation and preserves executable bytes through packaging.
  The script records revision/dirty state, binary/Cargo.lock checksums, toolchain,
  normalized archive times/ownership, Cargo features, ELF data, RPM requirements,
  and 168 resolved dependency license inventories/text sets (including Iced's
  workspace license where its subcrate archive omits a copy). MIT project text is
  included. Original upstream license alternatives are retained in the inventory;
  legacy Cargo slash alternatives are normalized to OR for RPM metadata.
- Initial isolated rpmbuild attempts exposed missing helper paths, then absent
  file-attribute macro loading. The builder now supports an extracted rpm-build
  helper directory and refuses an RPM missing generated libc/libgcc ELF requirements.
  Normal builders use the installed rpm-build helpers. Explicit runtime requirements
  add libwayland-client/cursor, libxkbcommon, Noto sans/monospace variable fonts;
  xkeyboard-config and font infrastructure resolve transitively through dnf.
- Desktop-file validation and Python syntax compilation passed. Provisional package
  built using the existing release executable, with source provenance explicitly
  marked externally supplied/unverified. Repeating packaging with identical inputs
  produced byte-identical RPMs. This checks packaging repeatability, not independent
  Rust recompilation across machines. The final normal-build candidate is next.
- dnf installation into `/tmp/mytthy-cleanroot` passed and automatically installed
  eight runtime dependency packages. `dnf check` passed. No Rust/Cargo is installed.
  Installed executable checksum matches the verified lifecycle candidate:
  `4e955d16cdd22766019916e0a9978efa6990bb0604da3d9ae3208a5d45dccc13`.
  Unsigned local package signature checking was skipped by dnf's local-package
  policy, not disabled for repository dependencies. This installroot needed
  `tsflags=nocontexts`; normal SELinux labelling/full clean desktop remain unverified.
- `run-installed.sh` bwrap isolation passed a non-GUI Zsh/UID/devpts/license smoke
  check using only the root's /usr, libraries/fonts, private /dev and /proc; /tmp is
  shared for the private compositor socket/fixtures. It does not start a compositor.
  Use `wrapper=[script, installroot]`, binary `/usr/bin/mytthy`, and disposable HOME
  with the native harness. Host /usr is not mounted. The root is a synthetic user
  environment; normal account-shell behavior still needs native installed checks.
- Remaining: source-verified locked build on integrated dev, installed native
  lifecycle/usability/performance matrix, normal supported-desktop/SELinux check,
  release/signing decisions and final release documentation. MYT-018 stays open.

### Source-verified private RPM handoff · 2026-12-06

- Recipe/default-build correction committed at 3521476 after merging integrated
  lifecycle/MIT dev. The packaging script now uses `cargo build --locked --release
  --bin mytthy`, matching the tested default feature set exactly; using an equivalent
  explicit feature list can change Cargo artifact identity and is unnecessary.
- Clean source revision: `3521476abe266bac5890742f3dadabffc0036234`.
  Normal locked build passed, with no dirty source files. Binary remains
  `4e955d16cdd22766019916e0a9978efa6990bb0604da3d9ae3208a5d45dccc13`.
  The source-verified private RPM is
  `dist/private/mytthy-0.1.0-0.1.preview.fc45.x86_64.rpm`, SHA256
  `9372cf92c3570a7f55142df53b04c2d6e1cd7dfd02fd33dffe52b2c3fede4b5d`.
  It is unsigned and marks release verification pending. Copy the ignored dist
  output into the coordinator's durable checkout before removing this worktree.
- Installed-root remove/reinstall checks passed. A synthetic settings file under
  `/var/tmp/mytthy-eval-config/mytthy/settings.toml` retained its font setting and
  unknown key unchanged, and the installed binary checksum remained identical.
  `/tmp/mytthy-cleanroot` is available for coordinated native checks; do not mutate
  its package set while another owner uses it. No installed native check ran here.
- `run-installed.sh` is ready for the native harness as described above; pass
  `/usr/bin/mytthy` and disposable HOME. The usability owner was informed that the
  root is available. Package bytes/metadata differ from the earlier provisional RPM,
  but the executable, recipe payload paths and runtime requirements match.
- Durable source-verified manifest, requirements, ELF audit, packaging checksums,
  and concise installation results are under
  `tasks/attachments/MYT-018-rpm-2026-12-06/`. Full temporary bootstrap/build logs
  remain under /tmp; the tracked summaries are the durable handoff.
- User updated capacity policy to wrap up at 5% remaining in the five-hour window
  (95% used), superseding the earlier 85% coordination reserve. Coordinator's latest
  reported usage was 78% five-hour / 12% weekly. Final MYT-014/015/016 and installed
  native/normal-desktop/SELinux gates remain tracked; MYT-018 is not closed.

### Coordinator integration checkpoint · 2026-12-06

- Integrated packaging tip 38be0b7 into dev. Copied the ignored source-verified
  candidate into the primary checkout's `dist/private/` and verified SHA256SUMS.
  Do not remove these local artifacts with completed worktrees. Source revision
  3521476 and binary checksum link the artifact to the passing lifecycle code.
- MYT-014 is complete and integrated; installed lifecycle replay remains a release
  boundary check. MYT-016 has fresh partial native coverage on the isolated
  installed executable, with remaining criteria explicitly open. MYT-015 has not
  started. The isolated root still contains the provisional RPM with identical
  executable/runtime requirements; install the final source-verified RPM after
  the usability owner releases the root and record metadata/checksum identity.

- Final source-verified RPM reinstalled into the idle isolated root successfully.
  dnf check and installed `rpm -V mytthy` passed; installed manifest records clean
  source 3521476 and locked-cargo-build provenance, with the same 4e955d… binary.
  Standard rpmkeys signature checking rejects this unsigned candidate as expected;
  `rpmkeys --checksig --nosignature` reports digests OK. No signature policy was
  changed. See `attachments/MYT-018-rpm-2026-12-06/final-installation.json`.
- Completed packaging worktree was removed after ancestry verification, artifact
  preservation and usability-owner relocation to the primary wrapper path.

### Capacity wrap-up · 2026-12-06

- User's revised threshold reached: 95% five-hour / 15% weekly used. Stop new
  verification batches and preserve current work; do not reset limits or spend
  credits automatically. Current work is cleared for this pause.
- MYT-014 complete; partial MYT-016 completion/recovery/foreground checks integrated.
  MYT-015 not started. Finish remaining MYT-016 native acceptance before measuring
  performance, then complete installed lifecycle/full shipped-feature checks and
  a normal clean Fedora 45 KDE Wayland desktop installation with SELinux behavior.
- Source-verified unsigned MIT candidate is preserved in primary `dist/private/`
  with SHA256SUMS and manifest. Final package is installed in the temporary root,
  with passing dnf consistency and file/digest integrity checks; this does not
  satisfy normal desktop/SELinux verification. Signing and publication remain
  separate release decisions; nothing was uploaded or tagged.
- Completed lifecycle/packaging worktrees were cleaned after integration. Retain
  the incomplete MYT-016 checkout and prior coordinator checkout. Temporary roots
  and compiled helpers may disappear; tracked scripts, compact evidence and task
  handoffs are authoritative. Recreate isolated tooling as documented on resume.

- Final MYT-016 checkpoint 487982a is integrated: narrow/enlarged multiline
  geometry passed no-match/pending/readiness/timeout transitions, with selection
  and caret preservation. It did not establish the narrow suggestion-menu case;
  broader native criteria remain open in MYT-016. All native sessions ended and
  the retained usability worktree is clean. Before resuming there, merge current
  dev into its branch so packaging, capacity policy and latest roadmap agree.
- Final document-link and diff checks passed. No source fixes or lockfile changes
  were needed; release preparation, MIT declaration, test tooling and evidence
  are committed locally. No remote push/publication was performed.
