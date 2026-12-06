# mytthy

mytthy is a native Wayland terminal emulator in Rust with independent tabs,
graphical font settings, app-owned editing and Zsh completion, mouse selection,
and Ctrl+C behavior that respects selection and foreground commands.

The initial 0.1.0 preview target is Fedora 45 KDE Plasma Wayland on x86_64.
The Iced frontend uses tiny-skia software rendering and Alacritty's terminal
engine. It has no X11/XWayland fallback. The candidate is currently private and
unsigned while release verification and signing are pending;
no public release artifact is available.

Follow [the project plan](PLAN.md) for requirements, milestones, and tasks.

This project is an exercise in vibe coding, using an AI-first development workflow from planning through implementation and verification.

## Install the private candidate

Use the RPM and matching checksum supplied for private evaluation. Install it
with dnf so application dependencies are resolved automatically:

```sh
sha256sum -c SHA256SUMS
sudo dnf install ./mytthy-0.1.0-0.1.preview.fc45.x86_64.rpm
mytthy
```

The application also appears as **mytthy** in the desktop launcher. Run it in a
native Wayland desktop session. No Rust toolchain, GTK libraries or manual shell
profile setup is needed by the installed application. The RPM resolves the
Wayland client/cursor libraries, xkbcommon and sans/monospace fonts as well as
ordinary ELF runtime dependencies. The desktop compositor and configured account
shell are part of the supported environment; the package does not change them.
Zsh provides the app-owned editor and completion. Other shells use normal PTY input.

Settings live in `$XDG_CONFIG_HOME/mytthy/settings.toml`, or
`~/.config/mytthy/settings.toml` when that variable is unset. The optional
`terminal_font_size_points` integer is edited through Settings. Removing the RPM
with `sudo dnf remove mytthy` leaves user settings and shell history intact.
Reinstall a newer candidate through `dnf install ./<candidate>.rpm`.

mytthy is licensed under [MIT](LICENSE). Keep this candidate private until release
acceptance and publication are approved. Flatpak is additional distribution work
tracked separately in MYT-024.

## Build and run

Use Rust 1.92 or later and a standard Linux linker. On Fedora, install the
toolchain and run from a KDE Plasma Wayland session.

```sh
sudo dnf install rust cargo gcc
cargo build --locked
cargo run --locked
```

The default frontend uses Iced and Alacritty with software rendering. It
loads the Wayland client and cursor libraries and xkbcommon from the
desktop runtime. Use `cargo check --locked --no-default-features --lib` to
check the shared library with frontend features disabled.

### Terminal controls

Open a tab with the + button or Ctrl+Shift+T. Switch with Ctrl+Tab or
Ctrl+Shift+Tab, and close the active tab with Ctrl+Shift+W.
Drag to select output, copy with Ctrl+Shift+C, and paste with Ctrl+Shift+V.
Open Settings to change the terminal font size for all tabs and save it
across relaunches.

At a supported Zsh prompt, edit commands in the panel below the transcript.
Enter submits the full draft and Shift+Enter inserts a newline. Foreground
programs and unsupported shells receive normal terminal input. At an idle
prompt, Ctrl+C copies the active selection, or clears an unselected draft
and forwards Ctrl+C. During foreground execution it forwards Ctrl+C even
with text selected. At a supported prompt, Tab opens command, path, and option suggestions from
Zsh. Use arrows or Tab to navigate, Enter to accept, and Escape to dismiss.
Accepting a suggestion leaves the draft editable. Coverage follows installed
Zsh completion definitions, with up to 128 suggestions per request.

## Build the private RPM

On the supported Fedora 45 x86_64 build environment, install the build tools:

```sh
sudo dnf install rust cargo gcc rpm-build desktop-file-utils
python3 packaging/rpm/build_private_rpm.py
```

The script builds only the Iced binary with locked Cargo dependencies, stages
its unchanged bytes, includes third-party license texts, and writes the private
RPM, checksum, build manifest, dependency list and feature/ELF audits under
`dist/private/`. It records the source revision, dirty state, toolchain and binary
checksum. Use a clean committed checkout for a review candidate. The
`--binary /path/to/mytthy` option is for provisional packaging experiments; its
manifest explicitly does not assert source provenance. The packaging procedure
normalizes archive timestamps and ownership. Rebuilding the Rust executable
byte-for-byte across different build machines is not yet a verified guarantee.

Do not treat a successful build or dependency installation as release acceptance.
MYT-014/015/016 and the installed-package gate in MYT-018 must pass on the final
candidate. Signing and publication must be settled before public distribution.

## Troubleshooting

- If the application cannot connect to Wayland, start it from the supported KDE
  Wayland session and check `XDG_SESSION_TYPE` and `WAYLAND_DISPLAY`. There is no
  X11 fallback.
- If shell launch fails, the failed tab reports the executable and OS reason.
  Check that the account's configured shell exists and is executable; another tab
  can still be opened. Launch from a terminal to retain diagnostics.
- If settings cannot be read or saved, the UI reports the settings path and error.
  Check file/directory access. Existing unknown TOML keys are preserved on saving;
  replacing an invalid file requires the UI's explicit confirmation.
- Completion depends on installed Zsh definitions and startup configuration. A
  missing reply produces a recoverable error after five seconds. Dismiss/retry or
  edit normally; suggestions should stay in the app-owned editor. Include the RPM
  revision, shell configuration, steps and diagnostic text when reporting a problem.

## GTK4/VTE development reference

The original PTY window is available as `mytthy-gtk`. It uses GTK 4.18 or
later and VTE 0.78 or later. Install the development packages on Fedora or
in a dedicated [Toolbx](https://containertoolbx.org/install/) container.

```sh
sudo dnf install rust cargo gcc pkgconf-pkg-config gtk4-devel vte291-gtk4-devel
cargo run --locked --no-default-features --features gtk-frontend --bin mytthy-gtk
```

## Run the MYT-006 demos

The demos live under `src/` on the `prototype` branch. Both use Fedora packages `gtk4`, `vte291-gtk4` (VTE 0.78 or later),
`python3-gobject`, and `zsh`. Run either command from the repository root in a
Plasma Wayland session.

- **App-owned editor** — `python3 src/app-owned-input/main.py` loads your
  Zsh configuration with temporary history. Enter submits and Shift+Enter adds a
  line.
- **Earlier ZLE demo** — `python3 src/click-to-position/main.py` uses a
  disposable Zsh configuration and supports printable ASCII.

See the [MYT-006 Dev notes](tasks/MYT-006-prototype-click-to-position.md#dev-notes)
for checks to try in each demo.
