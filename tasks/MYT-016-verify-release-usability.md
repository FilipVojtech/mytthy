# MYT-016 Verify release usability

## Description

Verify NFR-2 with a fresh configuration. Check that settings are easy to find, the configured shell starts directly, and selection and clipboard behavior match the plan.

## Acceptance criteria

- Start with a fresh configuration. Verify discoverable settings, default shell launch, and expected mouse selection and clipboard behavior.

- Recheck MYT-BUG-001 empty/whitespace completion isolation and five-second
  recovery, including subsequent requests after cancellation or timeout.
- Spot-check path completion, no-match feedback, and foreground-program PTY
  input on the integrated build. These cases are not individually enumerated
  in the closed bug batch's final native verification notes.
- Recheck MYT-BUG-002 stable editor geometry through status/menu transitions,
  including multiline drafts, narrow width, enlarged font, focus and selection.

## Related requirements

- NFR-2 · Usable settings and predictable input behavior.
- NFR-4 · Native KDE Plasma Wayland verification.
- FR-1, FR-2, FR-3, FR-5, FR-6 · Core terminal acceptance.

## Dev notes

- The 2026-12-06 coordinator/reporter review retained closure of MYT-BUG-001
  and MYT-BUG-002 based on their recorded passing checks and merge af61d2a.
  The checks above provide release coverage; no planned overhaul replaces the
  fixes. Use isolated configuration and history files for native verification.
