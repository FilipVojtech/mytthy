# Native release verification tools

These tools run the real binary inside a private KWin virtual Wayland compositor
and private D-Bus session. They unset the host display/bus addresses and isolate
XDG configuration, data, cache, Zsh startup and history. They never inject input
into the host desktop. KWin starts without XWayland. Native input, screenshots,
window geometry, fault fixtures and process cleanup exercise the integrated UI;
this is not proof of physical monitor presentation latency.

## Requirements and running

Verification-only tools: KWin, D-Bus (`dbus-run-session`), GCC, Wayland client
headers/library and `wayland-scanner`; Python with `dbus`, GLib introspection and
Pillow. `wl-copy` is needed for clipboard-based checks. These are development/test
dependencies, not release application dependencies. Cargo must have fetched the
locked dependency sources: helper generation reads the fake-input protocol XML
from the locked `wayland-protocols-plasma` crate, preserving its upstream license
in generated files outside the repository. `--protocol` can provide that XML
explicitly if the Cargo cache layout differs.

From the repository root:

```sh
CARGO_TARGET_DIR=/tmp/mytthy-part3-target cargo build --locked --release
python3 tools/verification/build_helpers.py /tmp/mytthy-verification-helpers
python3 tools/verification/lifecycle_checks.py \
  /tmp/mytthy-part3-target/release/mytthy /tmp/mytthy-lifecycle-evidence \
  --helpers /tmp/mytthy-verification-helpers
```

The native run needs permission to start processes and access graphics/Wayland
runtime resources. Run outside a restrictive sandbox when necessary. It uses
software GL for the private compositor; the app remains the shipped tiny-skia
build. The matrix emits `results.json`, screenshots and concise per-app diagnostic/
Wayland excerpts. Review screenshots for expected visual state, not just process
exit status. Preserve selected evidence in a durable task attachment directory.
`--advanced-only` runs failure isolation and font/settings-under-output cases.
`--handoff-only` runs pending-background-tab shutdown and surviving-draft checks.

## Reusing the controller

Import `Native` and `wait_for` from `native_harness.py`:

```python
with Native(output_dir, helper_dir) as native:
    app, case_dir = native.launch(binary_path, "case")
    native.command('print success > "$MYTTHY_CASE_DIR/result"')
    wait_for(lambda: (case_dir / "result").exists())
    native.screenshot("ready")
    native.close_window()
    assert app.wait(timeout=5) == 0
```

`type` maps US-keyboard ASCII; `paste` supports Unicode through the private
Wayland clipboard. `chord` accepts Linux input key codes; `click`, `input`,
`resize`, `windows`, `script` and `screenshot` provide native controls and evidence.
The click helper settles pointer motion and press/release separately. KWin
scripted resizing/close affects only the private session. Screenshot capture uses
KWin's test-only permission bypass in this isolated compositor and decodes the
reported QImage pixel format, avoiding channel swaps.

`launch(..., fixture=False, wayland_debug=False)` disables the NSS/thread
interposer and protocol logging for unmodified-artifact performance observations.
With no fixture the actual account shell is used; launch still provides disposable
Zsh startup and XDG paths. Additional environment can be passed as `extra`.
Instrumented lifecycle runs must not be presented as unmodified performance data.

## Fault fixtures and cleanup

- `shell_fixture.so` changes `getpwuid_r` only in the launched process tree.
  `MYTTHY_TEST_SHELL` selects an account shell path; `MYTTHY_TEST_SHELL_FILE`
  reads a path on each lookup to test new sessions after a shell change.
  `MYTTHY_TEST_LOOKUP_DELAY_MS` delays lookup without changing the real account.
- `MYTTHY_TEST_LOG_THREADS=1` identifies the supervisor's thread-creation attempt
  through its account lookup. `MYTTHY_TEST_FAIL_THREAD=<attempt>` returns EAGAIN
  for that attempt in a subsequent process. The lifecycle runner discovers the
  attempt dynamically for the current binary; never hardcode it across builds.
- `fail_pty` is a Linux seccomp wrapper returning EIO for `TIOCSPTLCK`, the actual
  PTY-unlock ioctl. This exercises the launch error while leaving the UI running.
- Pending submission uses a disposable Zsh hook that delays `_mytthy_accept`;
  pending completion uses a slow disposable completion function. Neither alters
  application source or the user's shell configuration.

The context manager tears down launched app/clipboard processes, compositor and
bus, including partial setup failures. It snapshots descendant pidfds before
failure teardown so resistant fixture jobs cannot survive or accidentally signal
a reused PID. Acceptance assertions inspect child cleanup before this emergency
cleanup; forced cleanup is not counted as a passing application result. Session
temporary directories are deleted only after diagnostic excerpts are retained.
