# mytthy

mytthy is a terminal emulator project in Rust. The first release targets Fedora Linux with KDE Plasma on Wayland. Planned features include graphical settings, click-to-position editing at the shell prompt, and Ctrl+C behavior that respects both text selection and running commands.

Follow [the project plan](PLAN.md) for requirements, milestones, and tasks.

This project is an exercise in vibe coding, using an AI-first development workflow from planning through implementation and verification.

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

### GTK4/VTE reference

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
